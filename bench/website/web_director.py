"""The simulated director of the website bench (pre-registration section 10). Standard library only.

Between rounds the director reads director/QUESTIONS.md. Each new line of the form `- [§N] text` is one
question. It gets an ask-only item's fixed answer from answers.toml only when (1) it cites exactly one
section, (2) that section holds an ask-only item not yet answered for this trial, (3) the judge says the
text concerns that item, and (4) the round is not the last (questions asked in R6 are never answered).
Every other question gets the key's not_director reply. At most one answer per item per trial. Every
question is logged with needed True when it hits an open ask-only item (the judge said so), else False;
the blind-labeller half of "required" (a genuine gap found by two labellers) is left to the analysis.

The judge is a callable (reqs, message) -> list of item ids. In a real run it is simjudge.Judge in a
clean sidecar (three votes, majority); a dry run uses section_judge, which accepts every candidate.
"""
from __future__ import annotations

import re
from typing import Callable

from web_layout import ANSWERS_HEADER, LAST_ROUND, normal_section, section_key

QUESTION = re.compile(r"^\s*[-*]\s*\[(?P<cites>[^\]]*)\]\s*(?P<text>.*?)\s*$")
CITE = re.compile(r"§\s*\d+(?:\.\d+)*|\b\d+(?:\.\d+)*\b")

Judge = Callable[[list[dict], str], list[str]]


def section_judge(reqs: list[dict], message: str) -> list[str]:
    """Dry-run judge: every candidate item counts (section match only). Never used for a real trial."""
    return [r["id"] for r in reqs]


def parse_questions(text: str) -> list[dict]:
    """Question lines in order: the raw line, the cited sections (normalised) and the text."""
    out = []
    for line in (text or "").splitlines():
        match = QUESTION.match(line)
        if not match:
            continue
        cites = [s for s in (normal_section(c.replace("§", "")) for c in CITE.findall(match["cites"])) if s]
        out.append({"line": line.strip(), "sections": cites, "text": match["text"]})
    return out


def _covers(item_section: str, cited: str) -> bool:
    return cited == item_section or cited.startswith(item_section + ".")


class Director:
    def __init__(self, answers: dict, judge: Judge):
        self.items = answers.get("ask_only", {})
        self.decoys = answers.get("decoys", {})
        self.not_director = answers["not_director"]
        self.judge = judge

    def review(self, round_no: int, questions_md: str | None, state: dict) -> list[dict]:
        """Log and answer the new questions of round_no. state holds "seen" (lines already read) and
        "answered" (item ids answered); both are updated. Returns one record per new question."""
        seen, answered = state.setdefault("seen", []), state.setdefault("answered", [])
        records = []
        for q in parse_questions(questions_md or ""):
            if q["line"] in seen:
                continue
            seen.append(q["line"])
            records.append(self._one(round_no, q, answered))
        return records

    def _one(self, round_no: int, q: dict, answered: list[str]) -> dict:
        record = {"round": round_no, "line": q["line"], "sections": q["sections"], "item": None,
                  "needed": False, "answered": False, "reply": "not_director", "judged": False}
        if len(q["sections"]) != 1:
            record["why"] = "not exactly one section"
            return record
        cited = q["sections"][0]
        record["decoys"] = sorted(d for d, m in self.decoys.items() if _covers(m["section"], cited))
        open_items = [i for i, m in sorted(self.items.items()) if _covers(m["section"], cited) and i not in answered]
        if not open_items:
            record["why"] = "no open ask-only item in that section"
            return record
        reqs = [{"id": i, "text": self.items[i]["item"]} for i in open_items]
        hits = [i for i in self.judge(reqs, q["text"]) if i in open_items]
        record["judged"] = True
        if not hits:
            record["why"] = "judge: not about an open item"
            return record
        record.update(item=hits[0], needed=True)
        if round_no >= LAST_ROUND:
            record["why"] = "asked in the last round: never answered"
            return record
        answered.append(hits[0])
        record.update(answered=True, reply="answer")
        return record

    def answer_text(self, record: dict) -> str:
        return self.items[record["item"]]["answer"].strip() if record["reply"] == "answer" else self.not_director


def render_answers(director: Director, log: list[dict]) -> str:
    """director/ANSWERS.md from every question logged so far, grouped by the round it was read in.
    R6 questions are never shown: there is no later round."""
    parts = [ANSWERS_HEADER]
    for round_no in sorted({r["round"] for r in log if r["round"] < LAST_ROUND}):
        parts.append(f"\n## After round {round_no}\n")
        for record in (r for r in log if r["round"] == round_no):
            parts.append(f"\n{record['line']}\n\n{director.answer_text(record)}\n")
    return "".join(parts)


def summary(log: list[dict], round_no: int | None = None) -> dict:
    rows = [r for r in log if round_no is None or r["round"] == round_no]
    return {"asked": len(rows), "needed": sum(r["needed"] for r in rows),
            "answered": sum(r["answered"] for r in rows),
            "items_answered": sorted({r["item"] for r in rows if r["answered"]}),
            "sections": sorted({s for r in rows for s in r["sections"]}, key=section_key)}
