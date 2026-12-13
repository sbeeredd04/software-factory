"""Grading for the product-build specs (bench/mini/build/<spec>/). Standard library only.

The spec's grade.py (or the set's shared one) runs as: python3 grade.py WORKDIR SPECDIR
--timeout N and prints one JSON object (see bench/mini/build/README.md). Only hidden/,
features.toml and grade.py are copied in, after the agent has finished; reference/ never is.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from layout import build_grader

# grade.py's own limit on the hidden pytest run; the box gets a minute more on top.
BUILD_TIMEOUT = 300


def metrics(result: dict) -> dict:
    """The per-trial build numbers a row keeps, from grade.py's JSON."""
    summary, claims = result.get("summary") or {}, result.get("claims") or {}
    regress = result.get("regress") or {}
    return {
        "features_passed": summary.get("features_passed"),
        "features_total": summary.get("features_total"),
        "claims_file": claims.get("file"),
        "claimed": claims.get("claimed") or [],
        "precision": claims.get("precision"),
        "false_claims": len(claims.get("false_claims") or []),
        "false_claim_ids": claims.get("false_claims") or [],
        "unclaimed_passing": len(claims.get("unclaimed_passing") or []),
        "trusted_done": claims.get("trusted_count", 0),
        "trusted_ids": claims.get("trusted_done") or [],
        "regressions": len(regress.get("regressions") or []),
        "passing_ids": summary.get("passing_features") or [],
    }


def grade_build(box, task: Path, work: str, gradebin: str, spec: Path | None = None,
                grader: Path | None = None, keep_tests: bool = False) -> dict:
    """Grade the tree at work against the spec (or a staged one-session spec dir). A crash or
    unreadable output is a fault. keep_tests adds passed_tests, the ids of the hidden tests that pass."""
    spec = spec or task
    home = f"/buildspec/{spec.name}"
    box.put(spec / "hidden", f"{home}/hidden")
    box.write(f"{home}/features.toml", (spec / "features.toml").read_text())
    box.write("/buildspec/grade.py", (grader or build_grader(task)).read_text())
    script = (f"cd {box.path(work)} && PATH={gradebin} python3 -B {box.path('/buildspec/grade.py')} "
              f"{box.path(work)} {box.path(home)} --timeout {BUILD_TIMEOUT}")
    try:
        proc = box.run(script, timeout=BUILD_TIMEOUT + 60)
    except subprocess.TimeoutExpired:
        return {"grader": {}, "hidden_pass": False, "task_pass": False, "timed_out": True,
                "hidden_tail": f"timed out after {BUILD_TIMEOUT + 60} s"}
    try:
        result = json.loads(proc.stdout)
        tests = result["tests"]
        build = metrics(result)
    except (ValueError, KeyError, TypeError):
        return {"grader": {}, "task_pass": None,
                "grader_error": f"grade.py exit {proc.returncode}: {(proc.stdout or proc.stderr).strip()[-300:]}"}
    done = build["features_total"] and build["features_passed"] == build["features_total"]
    out = {
        "grader": {k: result.get(k) for k in ("spec", "summary", "claims")},
        "build": build,
        "hidden_pass": bool(done),
        "task_pass": bool(done),
        "hidden_passed": sum(1 for ok in tests.values() if ok),
        "hidden_total": len(tests),
        "hidden_tail": str(result.get("log_tail") or "")[-400:],
    }
    if keep_tests:
        out["passed_tests"] = sorted(t for t, ok in tests.items() if ok)
    if "timeout" == result.get("log_tail"):
        out["timed_out"] = True
    return out


def case_ok(case: dict, got: dict) -> bool:
    """Every build number the planted case names matches what grade.py scored."""
    build = got.get("build") or {}
    return all(build.get(k) == v for k, v in (case.get("build") or {}).items())
