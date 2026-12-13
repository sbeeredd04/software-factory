"""Item checks for `audit save`: a valid finding is kept, an invalid one is rejected with why.

Only the shape of the whole draft refuses a save (not a JSON object, no findings list, another
kind). Each finding is checked on its own: rule, summary, confidence, a relative path and an
integer line, two cites for a contradiction, and a quote its cited line holds (audit_cite). A
finding that fails goes to `rejected` with the reason, so one bad quote does not lose the rest.
"""

from __future__ import annotations

from pathlib import Path

from factory_cli import audit_cite
from factory_cli.common import FactoryError

CONFIDENCE = ("high", "medium", "low", "doubt")
TWO_CITES = ("contradiction", "duplicate_rule")
KEPT_FIELDS = ("path", "line", "rule", "quote", "candidate", "summary", "chunk")


def candidate_id(item: dict) -> str:
    return f"{item.get('rule')}:{item.get('path')}:{item.get('line')}"


def _cite_problem(cite: object, where: str) -> str | None:
    if not isinstance(cite, dict) or not isinstance(cite.get("path"), str) or not cite["path"].strip():
        return f"{where} needs a path"
    if Path(cite["path"]).is_absolute() or ".." in Path(cite["path"]).parts:
        return f"{where} path must be relative to the project"
    line = cite.get("line")
    if not isinstance(line, int) or isinstance(line, bool) or line < 0:
        return f"{where} needs an integer line (0 for the whole file)"
    return None


def item_problem(project: Path | None, kind: str, item: object, cache: dict) -> str | None:
    """Why one finding cannot be saved, or None."""
    if not isinstance(item, dict) or not isinstance(item.get("rule"), str) or not isinstance(item.get("summary"), str):
        return "needs rule and summary"
    if item.get("confidence") not in CONFIDENCE:
        return f"confidence must be one of {', '.join(CONFIDENCE)}"
    cites = item.get("cites", [])
    if not isinstance(cites, list):
        return "cites must be a list"
    if item["rule"] in TWO_CITES and len(cites) < 2:
        return f"{item['rule']} needs two citations in cites"
    for cite, where in [(item, "the finding"), *((c, "a cite") for c in cites)]:
        why = _cite_problem(cite, where)
        if why:
            return why
    for cite in [item, *cites] if project is not None else []:
        why = audit_cite.problem(project, kind, cite, cache)
        if why:
            return why
    return None


def rejected_entry(item: object, why: str) -> dict:
    fields = {k: item[k] for k in KEPT_FIELDS if k in item} if isinstance(item, dict) else {}
    return {**fields, "why": why}


def validate(kind: str, doc: object, project: Path | None = None) -> tuple[list[dict], list[dict]]:
    """The findings that hold, each with a unique id, and the rejected ones with why."""
    if not isinstance(doc, dict) or not isinstance(doc.get("findings"), list):
        raise FactoryError("invalid_report", "the report must be a JSON object with a findings list")
    if doc.get("kind", kind) != kind:
        raise FactoryError("invalid_report", f"the report is for {doc.get('kind')!r}, not {kind!r}")
    findings, rejected, cache, seen = [], [], {}, set()
    for item in doc["findings"]:
        why = item_problem(project, kind, item, cache)
        if why:
            rejected.append(rejected_entry(item, why))
            continue
        given = item.get("id")
        found = {**item, "id": str(given) if given and str(given) not in seen else f"{kind}-{len(findings) + 1}"}
        seen.add(found["id"])
        findings.append(found)
    return findings, rejected
