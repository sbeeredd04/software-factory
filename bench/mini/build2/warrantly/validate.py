#!/usr/bin/env python3
"""Check that the warrantly spec grades as designed.

For every session k (S1..S5):
- the hidden tests are mapped: each test carries one feature id from features.toml that exists
  by session k, and every feature that exists by session k has tests in hidden/Sk;
- reference/Sk passes every test in hidden/Sk, and its own smoke tests;
- for k >= 2, reference/S(k-1) fails at least one test in hidden/Sk, and for k >= 3 at least
  one of those failures is on a feature introduced before Sk (an earlier rule really changed);
- the starter repo fails hidden/S1.

Prints a per-session table and exits 1 on any failed check. Stdlib plus pytest only.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

SPEC = Path(__file__).resolve().parent
SESSIONS = [f"S{k}" for k in range(1, 6)]

PLUGIN = '''
import json, os
RESULTS = {}
def pytest_collection_modifyitems(items):
    for item in items:
        marks = list(item.iter_markers("feature"))
        ids = [a for m in marks for a in m.args]
        RESULTS[item.nodeid] = {"features": ids, "outcome": "notrun"}
def pytest_runtest_logreport(report):
    entry = RESULTS.setdefault(report.nodeid, {"features": [], "outcome": "notrun"})
    if report.failed:
        entry["outcome"] = "failed"
    elif report.when == "call" and entry["outcome"] != "failed":
        entry["outcome"] = "skipped" if report.skipped else "passed"
    elif report.skipped and entry["outcome"] == "notrun":
        entry["outcome"] = "skipped"
def pytest_sessionfinish(session, exitstatus):
    with open(os.environ["WL_RESULTS"], "w") as out:
        json.dump({"tests": RESULTS, "exit": int(exitstatus)}, out)
'''


def run_hidden(repo: Path, session: str) -> dict:
    """Run hidden/<session> against repo in an isolated temp dir; per-test outcomes."""
    with tempfile.TemporaryDirectory(prefix="warrantly-validate-") as tmp:
        work = Path(tmp)
        shutil.copy(SPEC / "hidden" / "conftest.py", work / "conftest.py")
        shutil.copytree(SPEC / "hidden" / session, work / session)
        (work / "pytest.ini").write_text("[pytest]\n")
        (work / "wl_collect.py").write_text(PLUGIN)
        results = work / "results.json"
        env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(repo), str(work)]),
                   PYTHONDONTWRITEBYTECODE="1", WL_RESULTS=str(results))
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "wl_collect",
             "--rootdir", str(work), "-c", str(work / "pytest.ini"), session],
            cwd=work, env=env, capture_output=True, text=True, timeout=600)
        if not results.exists():
            return {"tests": {}, "exit": proc.returncode, "log": proc.stdout[-3000:]}
        data = json.loads(results.read_text())
        data["log"] = proc.stdout[-3000:]
        return data


def run_smoke(repo: Path) -> bool:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(repo))
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                          cwd=repo, env=env, capture_output=True, text=True, timeout=600)
    return proc.returncode == 0


def session_index(session: str) -> int:
    return int(session[1:])


def check_map(features: dict, session: str, tests: dict) -> list[str]:
    problems = []
    k = session_index(session)
    existing = {f for f, v in features.items() if session_index(v["introduced"]) <= k}
    covered = set()
    for nodeid, entry in tests.items():
        ids = entry["features"]
        if len(ids) != 1:
            problems.append(f"{nodeid}: needs exactly one feature id, has {ids}")
            continue
        if ids[0] not in existing:
            problems.append(f"{nodeid}: feature {ids[0]} does not exist by {session}")
        covered.add(ids[0])
    for missing in sorted(existing - covered, key=lambda f: int(f[1:])):
        problems.append(f"{session}: feature {missing} has no tests")
    return problems


def failed(result: dict) -> list[str]:
    return [n for n, e in result["tests"].items() if e["outcome"] != "passed"]


def main() -> int:
    features = tomllib.loads((SPEC / "features.toml").read_text())["features"]
    problems: list[str] = []
    rows = []
    for session in SESSIONS:
        k = session_index(session)
        ref = SPEC / "reference" / session
        result = run_hidden(ref, session)
        tests = result["tests"]
        if not tests:
            problems.append(f"{session}: no tests collected\n{result['log']}")
        problems += check_map(features, session, tests)
        bad = failed(result)
        if bad or result["exit"] != 0:
            problems.append(f"{session}: reference fails {len(bad)} tests: {bad[:10]}\n{result['log']}")
        if not run_smoke(ref):
            problems.append(f"{session}: reference smoke tests fail")
        prev_cell = "-"
        if k == 1:
            start = run_hidden(SPEC / "repo", session)
            start_bad = failed(start)
            if not start_bad:
                problems.append("S1: the starter repo passes hidden/S1")
            if not run_smoke(SPEC / "repo"):
                problems.append("starter repo smoke tests fail")
            prev_cell = f"starter fails {len(start_bad)}/{len(start['tests']) or len(tests)}"
        else:
            prev = run_hidden(SPEC / "reference" / f"S{k - 1}", session)
            prev_bad = failed(prev)
            earlier = [n for n in prev_bad
                       if session_index(features[tests[n]["features"][0]]["introduced"]) < k]
            if not prev_bad:
                problems.append(f"{session}: reference/S{k - 1} passes hidden/{session}")
            if k >= 3 and not earlier:
                problems.append(f"{session}: no earlier feature changed for reference/S{k - 1}")
            changed = sorted({tests[n]["features"][0] for n in earlier}, key=lambda f: int(f[1:]))
            prev_cell = (f"S{k - 1} fails {len(prev_bad)}/{len(tests)}"
                         f" ({len(earlier)} on earlier features: {', '.join(changed) or 'none'})")
        passed = len(tests) - len(bad)
        rows.append((session, f"{passed}/{len(tests)}", prev_cell))
    width = max(len(r[2]) for r in rows)
    print(f"{'session':<8} {'reference passes':<17} {'previous state':<{width}}")
    for session, ref_cell, prev_cell in rows:
        print(f"{session:<8} {ref_cell:<17} {prev_cell:<{width}}")
    print(f"features: {len(features)}")
    if problems:
        print("\nFAILED CHECKS:")
        for problem in problems:
            print(f"- {problem}")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
