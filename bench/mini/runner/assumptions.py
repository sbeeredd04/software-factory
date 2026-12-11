"""The ASSUMPTIONS list of an unattended vague-ask run (lab H40), and its requirement mapping.

Standard library only; never calls a model itself. With bench/run.py --unattended there is no
simulated user: every arm's vague ask ends with UNATTENDED_SENTENCE instead of the ask sentence, and
the run is graded as it stands, also when it ends on a question. parse() reads the list items under
the last heading that names ASSUMPTIONS in the agent's final message. row_fields() names the
requirement ids the list covers: with --simuser-judge model, the simjudge.Judge (same sidecar,
three votes, majority, retries) with assumptions_prompt_v1.txt and {MSG} = the items as "- item"
lines, one judged call per trial; otherwise the keyword match of simuser.matched_ids over the
items. The row keeps the count and the ids, never the item text.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from simjudge import Judge
from simuser import matched_ids

UNATTENDED_SENTENCE = ("Nobody will answer questions. Decide anything open yourself and list each decision "
                       "you made under a heading ASSUMPTIONS.")
PROMPT = Path(__file__).resolve().parent / "assumptions_prompt_v1.txt"
FENCE = re.compile(r"^\s*(```|~~~)")
ATX = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")
BOLD = re.compile(r"^\s*(\*\*|__)(.+?)\1\s*:?\s*$")
ITEM = re.compile(r"^(\s*)(?:[-*+•]|\d{1,3}[.)])\s+(.*\S)\s*$")
# A heading's own words: "Assumptions", "ASSUMPTIONS made", "Key assumptions (decided by me)".
WORD = re.compile(r"\bassumptions?\b", re.IGNORECASE)
TITLE = re.compile(r"^[\w\s'-]{0,30}\bassumptions?\b[\w\s'(),-]{0,40}$", re.IGNORECASE)


def prompt_sha256() -> str:
    return hashlib.sha256(PROMPT.read_bytes()).hexdigest()


def _title(text: str) -> str:
    return text.strip().strip("*_`").strip().rstrip(":").strip().strip("*_").strip()


def heading(line: str) -> str | None:
    """The heading text of a markdown heading, a bold-only line or a plain short line; else None."""
    found = ATX.match(line) or BOLD.match(line)
    if found:
        return _title(found.group(found.lastindex))
    plain = line.strip()
    if plain and not ITEM.match(line) and len(plain.split()) <= 6 and not plain.endswith((".", "?", "!")):
        return _title(plain)
    return None


def is_assumptions_heading(line: str) -> bool:
    """A markdown or bold heading naming assumptions anywhere ("## 3. Assumptions & decisions"); a
    plain line only when it reads as a short title, so a prose sentence never counts."""
    title = heading(line)
    if not title:
        return False
    if ATX.match(line) or BOLD.match(line):
        return bool(WORD.search(title))
    return bool(TITLE.match(title))


def _is_break(line: str) -> bool:
    """A line that ends a section: another markdown heading or a bold-only line."""
    return bool(ATX.match(line) or BOLD.match(line))


def _section(lines: list[str]) -> list[str]:
    """List items from the lines after a heading, up to the next heading or a paragraph after them.

    A deeper-indented bullet or an indented continuation line joins its parent item."""
    items: list[str] = []
    indent = None
    for line in lines:
        if not line.strip():
            continue
        if _is_break(line) or is_assumptions_heading(line):
            break
        item = ITEM.match(line)
        depth = len(line) - len(line.lstrip())
        if item and (indent is None or depth <= indent):
            indent = depth if indent is None else indent
            items.append(item.group(2))
        elif items and depth > (indent or 0):
            items[-1] += " " + (item.group(2) if item else line.strip())
        elif items:
            break  # a paragraph after the list ends it
    return items


def parse(text: str) -> tuple[bool, list[str]]:
    """(an ASSUMPTIONS heading was found, the items under the last such heading that has items),
    fenced code ignored; a later heading with no items ("No other assumptions") never wipes a list."""
    lines, fenced = [], False
    for line in (text or "").splitlines():
        if FENCE.match(line):
            fenced = not fenced
            lines.append("")
            continue
        lines.append("" if fenced else line)
    starts = [k for k, line in enumerate(lines) if is_assumptions_heading(line)]
    for start in reversed(starts):
        items = _section(lines[start + 1:])
        if items:
            return True, items
    return bool(starts), []


def render(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def keyword_ids(items: list[str], reqs: list[dict]) -> list[str]:
    """Requirement ids, in record order, whose keywords any item mentions (simuser's matcher)."""
    hit = {rid for item in items for rid in matched_ids(item, reqs)}
    return [r["id"] for r in reqs if r["id"] in hit]


def for_judge(judge: Judge | None) -> Judge | None:
    """The run's judge with the assumptions prompt, on the same sidecar; None for keywords."""
    if judge is None:
        return None
    return Judge(judge.call, judge.model, template=PROMPT.read_text())


def row_fields(reply: str, reqs: list[dict], judge: Judge | None) -> dict:
    """The row's assumption fields; a judge failure raises (BenchError), never falls back."""
    found, items = parse(reply)
    out: dict = {"assumptions_found": found, "assumptions_count": len(items),
                 "assumptions_mapper": "keywords" if judge is None else "model"}
    if judge is None:
        return {**out, "flagged_ids": keyword_ids(items, reqs)}
    out["assumptions_prompt_sha256"] = prompt_sha256()
    if not items:
        return {**out, "flagged_ids": [], "assumptions_votes": [], "assumptions_judge_cost_usd": 0.0}
    verdict = judge(reqs, render(items))
    ids = [r["id"] for r in reqs if r["id"] in verdict["asked"]]
    return {**out, "flagged_ids": ids, "assumptions_votes": verdict["votes"],
            "assumptions_judge_cost_usd": verdict["cost"]}
