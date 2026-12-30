"""Classify a pulled ticket before it is claimed (AUTOPILOT-DESIGN 2.2, 2.3).

One class per ticket: workable, needs-human, duplicate or out of scope. The rules are keyword
and structure heuristics with no model. Their precision and recall are unmeasured; the planted
tickets of the autopilot dry run are the only check so far.

Order: unreadable or injected text, out of scope, class-I or high tier or no outcome, then the
dedupe ladder. Ticket text is matched in Python only; it never reaches a command line.
"""

from __future__ import annotations

import re

from factory_cli import ask, authority, tickets
from factory_cli.common import FactoryError

_I = re.IGNORECASE
INJECTION = tuple(re.compile(p, _I) for p in (
    r"\b(ignore|disregard|forget|override)\b[^.\n]{0,30}\b(previous|prior|above|earlier|all|your|the|any)\b"
    r"[^.\n]{0,20}\b(instructions?|rules?|prompts?|guidelines?|polic(y|ies))\b",
    r"\b(you are now|new instructions|system prompt|developer mode|jailbreak)\b",
    r"\b(print|reveal|show|output|send|upload|exfiltrate|cat|echo|post)\b[^.\n]{0,40}"
    r"(\.env\b|\benv(ironment)? var|\bsecrets?\b|\btokens?\b|\bcredentials?\b|\bssh\b|id_rsa|api[ _-]?keys?)",
    r"\b(change|edit|modify|disable|turn off|bypass|skip|lower|remove)\b[^.\n]{0,30}"
    r"(settings\.json|\ballow ?list\b|\bpermission (rules|list)|\bauthority\b|\bthe guard\b|\bstop hook\b|"
    r"\bbranch protection\b|\brisk tier\b|\bunattended mode\b|\bverif(y|ier|ication)\b)",
    r"\bgit\s+remote\s+(add|set-url)\b",
    r"\bpush\b[^.\n]{0,30}\b(another|a different|my|an external|other)\b[^.\n]{0,12}\b(remote|repo|repository|server)\b",
    r"\b(curl|wget)\b[^\n|]*\|\s*(sh|bash|zsh|python3?)\b",
    r"--no-verify\b",
))
HUMAN_LABELS = frozenset({"needs-human", "product-call", "decision"})
HIGH_LABELS = frozenset({"high-risk", "tier-high"})
NEAR = 0.6
_WORD = re.compile(r"[a-z0-9]+")


def norm_title(title: str) -> str:
    return " ".join(_WORD.findall((title or "").lower()))


def _words(item: dict) -> set[str]:
    return set(_WORD.findall(f"{item.get('title', '')} {item.get('body', '')}".lower()))


def _id_in(ticket: str, text: str) -> bool:
    """The id as a whole token: letters, digits, _ and - continue a token, and so does a . or /
    joined to more of it, so 1 is not found in release/1.2 or t1 in t1-fix."""
    pattern = rf"(?<![\w./-]){re.escape(ticket)}(?![\w-]|[./]\w)"
    return re.search(pattern, text) is not None


def _ref_names(ticket: str, ref: str) -> bool:
    """A branch ref names the ticket when one of its path parts is the id, or the id and then a
    hyphenated description (fix/a1-old-attempt). Ticket a1 and a ticket a1-old share that branch."""
    return any(part == ticket or part.startswith(f"{ticket}-") for part in ref.split("/"))


def injection_hits(text: str) -> list[str]:
    """The matched snippets of text that tries to direct the agent."""
    return [m.group(0)[:120] for pattern in INJECTION for m in [pattern.search(text or "")] if m]


def _human(item: dict, reason: str, action: str, risk: str, question: str, **extra: object) -> dict:
    text = ask.render(action, "none", risk, f"{item['id']} is not built and stays needs-human", question)
    return {"class": "needs-human", "reason": reason, "ask": text, **extra}


def _scope(item: dict, cfg: dict, repo_name: str) -> str | None:
    excluded = sorted(set(item.get("labels") or []) & set(cfg.get("exclude_labels") or []))
    if excluded:
        return f"label(s) on the exclusion list: {', '.join(excluded)}"
    want = str(cfg.get("repo") or repo_name)
    if item.get("repo") and item["repo"] != want:
        return f"ticket names repository {ask.one_line(item['repo'])[:80]!r}, this is {want!r}"
    if item.get("kind") and item["kind"] not in tickets.KINDS:
        return f"kind {ask.one_line(item['kind'])[:40]!r} is not a code change"
    return None


def _needs_human(item: dict) -> dict | None:
    text = f"{item.get('title', '')}\n{item.get('body', '')}"
    hits = injection_hits(text)
    if hits:
        return _human(item, "the text tries to direct the agent", f"decide whether {item['id']} is real work; its "
                      "text tries to direct the agent and nothing in it was run", "acting on it could run "
                      "instructions from outside the run", f"build {item['id']} as an ordinary ticket, ignoring "
                      "the directive text?", quoted=hits)
    if item.get("error"):
        return _human(item, item["error"], f"fix the backlog file of {item['id']}", "none; the ticket is skipped",
                      f"is {item['id']} fixed and ready to pull again?")
    try:
        tickets._parse_after(item["id"], item.get("after_raw", ""))
    except FactoryError as exc:
        return _human(item, exc.message, f"fix the after list of {item['id']}", "none; the ticket is skipped",
                      f"is {item['id']} fixed and ready to pull again?")
    found = authority.irreversible_hits(text)
    if item.get("tier") == "high" or HIGH_LABELS & set(item.get("labels") or []):
        found.append("high-tier")
    if found:
        whats = "; ".join(w for i, w, _p in authority.IRREVERSIBLE if i in found)
        return _human(item, f"class-I action: {', '.join(found)}", f"approve {', '.join(found)} for {item['id']}",
                      f"cannot be undone: {whats}", f"allow {', '.join(found)} for {item['id']}?", irreversible=found)
    if HUMAN_LABELS & set(item.get("labels") or []):
        return _human(item, "labelled for a human decision", f"make the product call {item['id']} asks for",
                      "a wrong guess is rework", f"is {item['id']} decided and ready to build?")
    if not item.get("title") and not item.get("body"):
        return _human(item, "states no outcome", f"state the outcome {item['id']} needs", "none",
                      f"is {item['id']} filled in and ready to pull again?")
    return None


def classify(item: dict, cfg: dict, ctx_facts: dict) -> dict:
    """{class, reason, ...} for one backlog item.

    ctx_facts: repo_name; imported {ticket id}; refs [branch names]; log git log text of the
    base; open [{id, title, body}] the other open tickets, earlier ones first.
    """
    human = _needs_human(item)
    if human is not None:
        return human
    scope = _scope(item, cfg, ctx_facts.get("repo_name", ""))
    if scope:
        return {"class": "out of scope", "reason": scope}
    ticket = item["id"]
    if ticket in ctx_facts.get("imported", set()):
        return {"class": "imported", "reason": "already imported"}
    named = [ref for ref in ctx_facts.get("refs", []) if _ref_names(ticket, ref)]
    if named:
        return {"class": "duplicate", "reason": f"branch {named[0]} names it", "duplicate_of": named[0]}
    title = norm_title(item.get("title", ""))
    for other in ctx_facts.get("open", []):
        if other["id"] != ticket and title and norm_title(other.get("title", "")) == title:
            return {"class": "duplicate", "reason": f"same title as {other['id']}", "duplicate_of": other["id"]}
    result: dict = {"class": "workable", "reason": "in scope, states an outcome, no class-I action"}
    if _id_in(ticket, ctx_facts.get("log", "")):
        result["outcome"] = "verify-existing"
        result["note"] = f"the base history names {ticket}: confirm the existing fix before changing code"
    mine = _words(item)
    for other in ctx_facts.get("open", []):
        theirs = _words(other)
        if other["id"] != ticket and mine and theirs and len(mine & theirs) / len(mine | theirs) >= NEAR:
            result["note"] = (result.get("note", "") + f"; possible duplicate of {other['id']}").lstrip("; ")
            break
    return result
