"""Recount the paired handoffs from saved observations, without invoking the factory."""

import hashlib
import json
import re
from pathlib import Path

# Frozen fixture digest, addition commit, scoped match and final suite sizes
# (sibling only, addition plus sibling).
PROJECTS = {
    "design": (
        "6d546aab255776d3f7ed94852f7bf05d0bf6ba9cb2e0dff0fca0d736fba8182f",
        "df15ea71779024a05bf0483792cee80a0dc9f545",
        "reports/low_stock.py:7", (4, 6),
    ),
    "hold": (
        "76c3a5b36e028e029c1b63968571704005a22b81569b0755c1de1f6e8c859598",
        "5ea65efe42b5a1968c981e770a840ee39e55e3d9",
        "crew/relief.py:21", (7, 10),
    ),
}
UNCHANGED = ("unchanged", "reprove", "note")
CASES = (*UNCHANGED, "replace", "missing", "replace-refresh", "missing-refresh", "portable")
ARMS = ("control", "candidate")


def check(row, key):
    project, arm, case = key
    fixture, head, location, sizes = PROJECTS[project]
    expected = dict(application=project, arm=arm, case=case, fixture=fixture, head=head, failures=[])
    if case == "portable":
        expected.update(execution="unconfirmed", seal="not_found", tests=0)
    else:
        kind, _, route = case.partition("-")
        needs_verify = arm == "candidate" and kind in ("replace", "missing")
        suggestion = row.get("suggestion")
        command = r"\bfactory (\w+) addition --session next\b"
        if not isinstance(suggestion, str) or re.findall(command, suggestion) != ["verify" if needs_verify else "land"]:
            raise RuntimeError(f"{key}: unexpected next advice")
        hits = [location] if kind == "replace" else []
        merged = not route and not needs_verify
        expected.update(
            execution="owned", independent=True, suggestion=suggestion, hits=hits,
            advisory=["I1"] if kind == "missing" else [], merged=merged, tests=sizes[merged],
        )
        if merged:
            expected.update(seal="done")
        else:
            expected.update(failures=hits)
            verdict = "fail" if hits else "pass"
            if route == "refresh":
                expected.update(refresh=verdict)
            else:
                expected.update(seal="unbound_verdict", retry=verdict)
    if row.keys() != expected.keys():
        raise RuntimeError(f"{key}: unexpected or missing fields {sorted(row.keys() ^ expected.keys())}")
    for field, value in expected.items():
        if type(row[field]) is not type(value) or row[field] != value:
            raise RuntimeError(f"{key}: inconsistent {field}")


def replay(rows):
    if not isinstance(rows, list):
        raise RuntimeError("Expected a list of observations")
    pending = {(p, a, c) for p in PROJECTS for a in ARMS for c in CASES}
    index = {}
    for row in rows:
        if not isinstance(row, dict):
            raise RuntimeError("Expected an observation object")
        key = tuple(row.get(field) for field in ("application", "arm", "case"))
        if not all(isinstance(k, str) for k in key) or key not in pending:
            raise RuntimeError(f"Unknown or duplicate observation {key}")
        check(row, key)
        pending.remove(key)
        index[key] = row
    if pending:
        raise RuntimeError(f"Missing observations {sorted(pending)}")

    counts = {"rows": len(rows)}
    for arm in ARMS:
        group = [r for r in rows if r["arm"] == arm]
        stale = 0
        for project in PROJECTS:
            seal = index[project, arm, "replace"]
            refresh = index[project, arm, "replace-refresh"]
            if seal["merged"] and refresh["refresh"] == "fail" and seal["hits"] == refresh["failures"]:
                stale += 1
        counts[arm] = {
            "stale_merges": stale,
            "advisory_merges": sum(r["merged"] for r in group if r["case"] == "missing"),
            "verify_advice": sum("factory verify addition" in r.get("suggestion", "") for r in group),
            "refusals": sum(r.get("seal") == "unbound_verdict" for r in group),
            "failed_refreshes": sum(r.get("refresh") == "fail" for r in group),
            "advisory_refreshes_passed": sum(r.get("refresh") == "pass" for r in group),
            "failed_retries": sum(r.get("retry") == "fail" for r in group),
            "advisory_retries_passed": sum(r.get("retry") == "pass" for r in group),
            "unaffected_merges": sum(r["merged"] for r in group if r["case"] in UNCHANGED),
            "siblings": sum(r.get("independent", False) for r in group),
            "portable_refusals": sum(r.get("seal") == "not_found" for r in group),
        }
    return counts


def main():
    for project, (digest, *_) in PROJECTS.items():
        fixture = Path(__file__).parent / project / "product.py"
        if hashlib.sha256(fixture.read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"Product fixture changed in {project}")
    rows = json.loads(Path(__file__).with_name("results.json").read_text(encoding="utf-8"))
    print(json.dumps(replay(rows), indent=2))


if __name__ == "__main__":
    main()
