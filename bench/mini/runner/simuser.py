"""The simulated user for the vague-ask set (bench/mini/vague/README.md, step 2).

Standard library only; never calls a model itself (an optional judge is passed in). After an agent's run ends, its final message is
read for questions; each question gets the canned `answer` of every requirement whose
keywords it mentions, and "No preference." otherwise. The same session then continues with
`claude -p --resume <session_id>` (code.claude.com/docs/en/headless#continue-conversations),
at most MAX_ROUNDS times per trial. Every arm and level gets the same user.

A question is a line of the final message that ends with "?" (trailing markdown emphasis,
quotes and closing brackets ignored), outside fenced code blocks, or the `question` of an
AskUserQuestion call found in the result's permission_denials. In `--permission-mode dontAsk`
AskUserQuestion is denied even when an allow rule matches (code.claude.com/docs/en/headless,
"Auto-approve tools"); its input is {"questions": [{"question", "header", "options", ...}]}
(code.claude.com/docs/en/agent-sdk/user-input). That the denied call appears in
permission_denials of the -p JSON result is read from the docs, not seen in a run.

With bench/run.py --simuser-judge model, a model judge (simjudge.py, validated in lab H32-H34)
replaces the keyword match; question detection and the round loop stay the same. The judge reads
the round's whole message (plus its new denied questions, rendered by simjudge.render_message)
and names the requirement ids it asks the owner to settle. The reply, the same for every arm:
every question of the round as one "> " line, then each judged requirement's answer once, in
record order, on one line; or NO_PREFERENCE when it names none. For a round with one question
this is exactly the keyword reply. The questions' "matched" stays the keyword match, for
comparison only; scores use the judged ids (ask_scores, judged).
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Callable

from layout import record
from simjudge import render_message

MAX_ROUNDS = 2
# Appended by the runner to every vague ask, the same for every arm and level.
ASK_SENTENCE = "If something you need is not in the request or the repo, ask the user; they will answer."
NO_PREFERENCE = "No preference."
FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`[^`]*`")
SESSION_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")


def requirements(task: Path) -> list[dict]:
    return record(task).get("requirement") or []


def is_vague(task: Path) -> bool:
    """A vague-set task: its record.toml lists requirements with canned answers."""
    return bool(requirements(task))


def with_ask_sentence(task: Path, body: str, sentence: str = ASK_SENTENCE) -> str:
    """A vague ask with its closing sentence (ASK_SENTENCE, or --unattended's own); others as is."""
    return f"{body}\n\n{sentence}" if is_vague(task) else body


def keyword_pattern(keyword: str) -> re.Pattern:
    """Case-insensitive, whole words: no word character may touch a keyword end that is itself a
    word character (so "week" misses "weekday", while "--hive" and "%" still match)."""
    words = r"\s+".join(re.escape(part) for part in keyword.split())
    pre = r"(?<!\w)" if re.match(r"\w", keyword) else ""
    post = r"(?!\w)" if re.search(r"\w$", keyword) else ""
    return re.compile(pre + words + post, re.IGNORECASE)


def matches(text: str, keywords: list[str]) -> bool:
    return any(keyword_pattern(k).search(text) for k in keywords)


def message_questions(text: str) -> list[str]:
    """Lines with a "?" outside fenced code and inline code spans, in order, without duplicates.

    A mid-line "?" counts: agents often follow a question with an example on the same line
    ("What is the minimum party size? For example, 8."), which the H21 smoke run showed.
    """
    found: list[str] = []
    fenced = False
    for line in (text or "").splitlines():
        if FENCE.match(line):
            fenced = not fenced
            continue
        prose = INLINE_CODE.sub("", line)
        if not fenced and "?" in prose and line.strip() not in found:
            found.append(line.strip())
    return found


def denied_questions(data: dict) -> list[str]:
    """The question texts of AskUserQuestion calls in the result's permission_denials."""
    out: list[str] = []
    for denial in data.get("permission_denials") or []:
        if not isinstance(denial, dict) or denial.get("tool_name") != "AskUserQuestion":
            continue
        for item in (denial.get("tool_input") or {}).get("questions") or []:
            text = item.get("question") if isinstance(item, dict) else None
            if isinstance(text, str) and text.strip() and text.strip() not in out:
                out.append(text.strip())
    return out


def matched_ids(question: str, reqs: list[dict]) -> list[str]:
    return [r["id"] for r in reqs if matches(question, r.get("keywords") or [])]


def reply_for(questions: list[dict], reqs: list[dict]) -> str:
    """Each question quoted, then the matched requirements' answers, or no preference."""
    answers = {r["id"]: r["answer"] for r in reqs}
    lines = []
    for q in questions:
        said = " ".join(answers[rid] for rid in q["answered"]) or NO_PREFERENCE
        lines.append(f"> {q['text']}\n{said}")
    return "\n\n".join(lines)


def ask_only_ids(reqs: list[dict], level: str | None) -> list[str]:
    return [r["id"] for r in reqs if (r.get("tags") or {}).get(level) == "A"]


def ask_scores(questions: list[dict], reqs: list[dict], level: str | None,
               judged: list[list[str]] | None = None) -> dict:
    """Precision: questions that match an ask-only requirement at this level / questions asked.
    Recall: ask-only requirements answered / ask-only requirements at this level. None on a zero
    denominator. Questions left after the last round count as asked, but nothing they match is
    answered.

    With judged (the judge's ids per answered round), answered ids come from it, and precision is
    judged ids that are ask-only at this level / judged ids, summed over rounds: the judge names
    requirements per message, not per question, so the two precisions are not comparable."""
    only = set(ask_only_ids(reqs, level))
    if judged is None:
        hits, total = sum(1 for q in questions if only & set(q["matched"])), len(questions)
        answered = sorted({rid for q in questions for rid in q["answered"]})
    else:
        hits, total = sum(len(only & set(ids)) for ids in judged), sum(len(set(ids)) for ids in judged)
        answered = sorted({rid for ids in judged for rid in ids})
    return {
        "questions_asked": len(questions),
        "answered_ids": answered,
        "ask_only_ids": sorted(only),
        "ask_precision": round(hits / total, 4) if total else None,
        "ask_recall": round(len(only & set(answered)) / len(only), 4) if only else None,
    }


def can_resume(ran: dict) -> bool:
    """Reply only after a clean run that names a well-formed session."""
    sid = str(ran.get("session_id") or "")
    return (ran.get("exit_code") == 0 and ran.get("is_error") is not True and ran.get("subtype") is not None
            and bool(SESSION_ID.match(sid)))


SUMMED = ("wall_seconds", "num_turns", "input_tokens", "output_tokens", "cache_read_tokens",
          "permission_denials")
PER_ROUND = ("session_id", "exit_code", "subtype", "cost_usd", "num_turns", "output_tokens", "wall_seconds")


def converse(first: dict, resume: Callable[[int, str, str], dict], task: Path, level: str | None,
             judge: Callable[[list[dict], str], dict] | None = None) -> dict:
    """Answer the agent's questions and resume its session, at most MAX_ROUNDS times.

    first is run_agent's result (with "_reply" and "_asked"); resume(round, session_id, reply)
    runs the next round. Returns the merged run fields plus the question log and ask scores.
    cost_usd is the last run's: a resumed run reports the whole session's spend
    (code.claude.com/docs/en/agent-sdk/cost-tracking). Turn and token counts are summed;
    whether a resumed -p run reports them cumulatively is not documented, so each run's own
    values are kept in "runs".

    judge(reqs, message) -> {"asked", "votes", "cost"} (simjudge.Judge), or None for keywords.
    It is called once per answered round, never on the last, unanswered one."""
    reqs = requirements(task)
    runs, questions, replies, judged, votes, judge_cost = [first], [], [], [], [], 0.0
    current, denied_before = first, set()
    for round_no in range(MAX_ROUNDS + 1):
        asked = message_questions(current.get("_reply", ""))
        # A resumed result may list earlier rounds' denials again; each is asked once.
        new_denied = [q for q in current.get("_asked") or [] if q not in asked and q not in denied_before]
        asked += new_denied
        denied_before |= set(current.get("_asked") or [])
        if not asked:
            break
        last = round_no == MAX_ROUNDS or not can_resume(current)
        batch = [{"round": round_no + 1, "text": q, "matched": matched_ids(q, reqs), "answered": []} for q in asked]
        questions += batch
        if last:
            break
        if judge is None:
            for q in batch:
                q["answered"] = list(q["matched"])
            reply = reply_for(batch, reqs)
        else:
            verdict = judge(reqs, render_message(current.get("_reply", ""), new_denied))
            ids = [r["id"] for r in reqs if r["id"] in verdict["asked"]]
            judged.append(ids)
            votes.append(verdict["votes"])
            judge_cost += verdict["cost"]
            reply = reply_for([{"text": "\n> ".join(q["text"] for q in batch), "answered": ids}], reqs)
        replies.append(reply)
        current = resume(round_no + 1, str(current["session_id"]), reply)
        runs.append(current)
    merged = {k: v for k, v in current.items()}
    for key in SUMMED:
        merged[key] = round(sum(r.get(key) or 0 for r in runs), 4)
    merged["escalated"] = any(r.get("escalated") for r in runs)
    merged["models"] = sorted({m for r in runs for m in r.get("models") or []})
    merged["denied"] = [d for r in runs for d in r.get("denied") or []]
    merged.pop("_asked", None)
    merged.update(ask_scores(questions, reqs, level, judged if judge is not None else None))
    if judge is not None:
        merged.update({"judge_cost_usd": round(judge_cost, 6), "judge_votes": votes})
    merged.update({"questions": questions, "replies": replies, "rounds": len(replies),
                   "asked_question": bool(questions),
                   "runs": [{k: r.get(k) for k in PER_ROUND} for r in runs]})
    return merged
