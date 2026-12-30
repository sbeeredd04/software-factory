"""Read-only comparison of trusted integrated checks under a single fixed plan.

The caller supplies the two independently selected revisions, never the union
of worker claims. Plan completeness, revision provenance, scope, check quality
and whether a blocked check is actionable remain external responsibilities.
"""
from __future__ import annotations

CATEGORIES = ("protect", "required", "optional")


def compare(plan, heads, before, after):
    """Return outcome changes, never a stop, merge or approval decision."""
    def unknown(reason):
        return {"schema": 1, "status": "unknown", "reason": reason}

    if type(plan) is not dict or set(plan) != set(CATEGORIES):
        return unknown("plan")
    names = set()
    for group in CATEGORIES:
        entries = plan[group]
        if type(entries) is not list or (group == "required" and not entries):
            return unknown("plan")
        for name in entries:
            if type(name) is not str or not name.strip() or name in names:
                return unknown("plan")
            names.add(name)
    if type(heads) not in (tuple, list) or len(heads) != 2:
        return unknown("heads")
    for head, report in zip(heads, (before, after)):
        if type(head) is not str or not head.strip() or type(report) is not dict or report.get("head") != head:
            return unknown("revision")
        checks = report.get("checks")
        if (type(checks) is not dict or checks.keys() != names
                or any(type(v) is not bool for v in checks.values())):
            return unknown("coverage")
    old = {k for k, passed in before["checks"].items() if passed}
    new = {k for k, passed in after["checks"].items() if passed}
    required = set(plan["required"])
    return {
        "schema": 1, "status": "observed",
        "added": sorted(new - old), "lost": sorted(old - new),
        "protected_open": sorted(set(plan["protect"]) - new),
        "required_open": sorted(required - new),
        "required_gained": sorted((new - old) & required),
        "optional_gained": sorted((new - old) & set(plan["optional"])),
    }
