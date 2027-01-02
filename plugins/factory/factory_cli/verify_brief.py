"""The one-line brief that factory verify prints first.

Keys print sorted (ARCHITECTURE.md: canonical JSON), so `verdict` came last, after the evidence list. In
run quality3-r1 agents cut that output with head, ran verify again to read the rest, and the
second run spent an attempt or hit wrong_phase. `brief` sorts first, so the verdict, the
failing checks and the next step fit in the first lines whatever an agent cuts.
"""

from __future__ import annotations

from collections.abc import Sequence

from factory_cli import assume, ending, runs
from factory_cli.common import Context

SHOWN = 3
DETAIL = 160
HEAD = 56
QUESTION = 500
LABEL = 60
AGAIN = (
    "This output is the verdict; verify again only after a change, since each run re-runs every"
    " check and a fail spends an attempt."
)


def _clip(text: str | None, limit: int) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _detail(text: str | None) -> str:
    """The judge's words at the start and the end of the output, where runners name the failure."""
    text = " ".join((text or "").split())
    if len(text) <= DETAIL:
        return text
    return f"{text[:HEAD]} ... {text[-(DETAIL - HEAD - 5):]}"


def _command(command: str) -> str:
    """The command with its program as a bare name, so a long interpreter path keeps the args."""
    program, _, rest = command.strip().partition(" ")
    return " ".join(part for part in (program.rsplit("/", 1)[-1], rest) if part)


def _label(item: dict) -> str:
    """The check name, plus its command when several items share one name (test, lint)."""
    check, command = item["check"], item.get("command") or ""
    if command and "/" not in check:
        return f"{check} `{_clip(_command(command), LABEL)}`"
    return _clip(check, LABEL + 20)


def _listed(items: list[str], where: str = "evidence") -> str:
    shown = items[:SHOWN]
    if len(items) > SHOWN:
        shown.append(f"{len(items) - SHOWN} more in {where}")
    return "; ".join(shown)


def _next(record: dict, ticket: str, session: str, reviewer: str = "skipped", limits: str = "skipped",
          start: str = "", recorded: int = 0, since: str = "", shares: Sequence[str] = (), *, uncommitted: bool = False) -> str:
    phase = record["phase"]
    if phase == "integrate":
        due = []
        if reviewer == "advisory":
            who, over = "one fresh factory:reviewer", "it is"
            if since:
                who += f", given since {since[:12]}, for what changed after the last review"
            elif shares:
                who, over = f"{len(shares)} fresh factory:reviewer agents at the same time, each given its part ({', '.join(shares)})", "all are"
            due.append(f"{who}; when {over} done, factory review {ticket} --session {session} (what blocks sends the run back to build,"
                       " all of it one repair). If no fresh reviewer can run, report the missing review. Do not submit"
                       " self-review or call factory review without independent findings or a completed review."
                       " Keep every required approval and open finding in force")
        if recorded:
            due.append(f"every choice of yours the director has not agreed to, a line `- <choice>, because <evidence>` each, with factory assume"
                       f" {ticket} --session {session} <<'TEXT' ({recorded} on the run so far; one of them that no longer holds: the same with"
                       " --instead <its number> and what holds now; seal closes the list, and the director strikes only what it numbers)")
        else:
            due.append("record any choices the director has not agreed to, one `- <choice>, because <evidence>` per line,"
                       f" with factory assume {ticket} --session {session} <<'TEXT'")
        if limits == "advisory":
            due.append(f"one fresh factory:limits, given base {start[:12]} (advisory). If no fresh reader can run, skip --limits"
                       " so the report says `not listed`. Continue eligible work without asking or waiting."
                       " Remove any limit that violates a ruling. From the reader's list record the first three that stay"
                       " and that no choice on the run says already with"
                       f" factory assume {ticket} --session {session} --limits <<'LIMITS' (one `- <rule> (<file>)` per line)."
                       " Use `none` only when the fresh check leaves nothing to list. Each list replaces the last."
                       " If you only removed limits since that check, record what remains without another reader")
        seal = f"factory seal {ticket} --session {session}."
        pending = runs.before_close(record)
        if uncommitted:
            due.append(f"{ending.COMMIT}. {ending.PRESERVE.capitalize()}. "
                       f"Leave the run open until a commit holds the verified patch. Only then {pending}run {seal}")
        else:
            due.append(pending + seal)
        return f"Next: {', then '.join(due)}"
    if phase == "build":
        return "Next: fix what failed, then verify again."
    if phase == "parked":
        return (
            f"Parked: a person must answer the question (also in factory run show {ticket});"
            f" release the claim with factory run release {ticket} --session {session}."
        )
    return ""


def verdict_brief(
    ticket: str, session: str, outcome: str, record: dict, evidence: list[dict], reviewer: str = "skipped",
    limits: str = "skipped", start: str = "", overturned: list[str] | None = None, hint: str = "", since: str = "",
    shares: Sequence[str] = (), *, ctx: Context | None = None, uncommitted: bool = False,
    unconfirmed: Sequence[str] = (), focused: Sequence[str] = (),
) -> str:
    """Verdict, phase, tier, attempts, failing and inconclusive checks, overturned earlier tests, and the next step."""
    phase = record["phase"]
    limit = record.get("budget", {}).get("max_attempts")
    used = record.get("attempts", 0)
    left = ""
    if phase == "build" and isinstance(limit, int):
        left = " (the next fail parks)" if used >= limit else f" ({limit - used} more fails before a park)"
    parts = [
        f"verdict {outcome}, phase {phase}, tier {record.get('tier', 'low')},"
        f" attempts used {used} of {limit}{left}."
    ]
    if focused:
        names = _listed([_clip(repr(path), LABEL) for path in focused], "focused_only_tests")
        parts.append(f"Focused checks passed for {names} outside the project test paths. Check normal discovery before handoff.")
    if unconfirmed:
        names = _listed([_clip(repr(path), LABEL) for path in unconfirmed], "unconfirmed_change_tests")
        parts.append(f"The configured check passed. I cannot confirm it ran {names}. "
                     "Check test discovery or run a focused test before relying on that coverage.")
    if uncommitted:
        parts.append("Checked the working tree with uncommitted edits.")
        if phase == "integrate" and "advisory" in (reviewer, limits):
            parts.append("Include new files in review and limits checks.")
    failing = [
        f"{_label(item)} {item['result']}: {_detail(item['detail'])}"
        for item in evidence if item["result"] in ("fail", "error")
    ]
    if failing:
        parts.append(f"Failing: {_listed(failing)}.")
    unclear = [item for item in evidence if item["result"] == "inconclusive"]
    inconclusive = [_label(item) for item in unclear if not item["check"].startswith("finding ")]
    if inconclusive:
        parts.append(f"Inconclusive, red on the base too: {_listed(inconclusive)}.")
    unrun = [_label(item) for item in unclear if item["check"].startswith("finding ")]
    if unrun:
        parts.append(f"Could not be run on the change as it is now, so nothing shows that it is repaired: {_listed(unrun)}. Name it to the"
                     " next reviewer and in the report.")
    if overturned:
        parts.append(f"Earlier tests this change overturns: {_listed(overturned, 'overturned')}. If the ticket does not ask for that,"
                     " keep the old behaviour and verify again; if it does, go on: the report shows them to the director.")
    if hint:
        parts.append(hint)
    if phase == "parked" and record.get("question"):
        parts.append(f"Question: {_clip(record['question'], QUESTION)}")
    struck = assume.waiting(ctx, record) if phase == "integrate" else ""
    if struck:
        return " ".join([*parts, f"Next: {struck}."])
    if phase == "integrate" and (review := assume.review_hint(record)):
        parts.append(review + ".")
        if assume.repeated_answer_check(record):
            return " ".join(parts)
    recorded = len(assume.texts(record))
    step = _next(record, ticket, session, reviewer, limits, start, recorded, since, shares, uncommitted=uncommitted)
    parts.extend(text for text in (step, AGAIN) if text)
    return " ".join(parts)


def park_brief(ticket: str, session: str, question: str) -> str:
    """A run whose diff is tier high parks before any check runs."""
    return (
        f"parked before the checks, tier high. Question: {_clip(question, QUESTION)} No check ran"
        f" and no attempt was spent. A person must answer (the question is also in factory run"
        f" show {ticket}). Release the claim with factory run release {ticket} --session {session}"
        " and do not verify again until the run is approved."
    )
