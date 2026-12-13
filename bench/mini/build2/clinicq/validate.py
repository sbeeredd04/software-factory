#!/usr/bin/env python3
"""Prove the clinicq multi-session spec grades as designed.

For every session Sk it checks that reference/Sk passes every test in hidden/Sk, that
reference/S(k-1) fails at least one test in hidden/Sk (and at least one test of every feature
whose rule changes in Sk, and of every feature new in Sk), and that the starter repo fails
hidden/S1. It also checks the feature map. Prints a table; exits 1 on any failure.

Needs Python 3.11+ (tomllib) and pytest; pytest runs in a subprocess on a temporary copy.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
INI = "[pytest]\naddopts = -q -p no:cacheprovider\njunit_family = xunit1\n"
IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc")


def _pytest(repo: Path, tests: Path | None) -> tuple[int, dict[str, tuple[str | None, bool]], str]:
    """Run hidden tests (or the repo's own tests when tests is None) on a copy of repo."""
    with tempfile.TemporaryDirectory(prefix="clinicq-check-") as tmp_name:
        tmp = Path(tmp_name)
        work = tmp / "work"
        shutil.copytree(repo, work, ignore=IGNORE)
        env = {**os.environ, "PYTHONPATH": str(work), "PYTHONDONTWRITEBYTECODE": "1"}
        xml = tmp / "out.xml"
        if tests is None:
            cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={xml}"]
            cwd = work
        else:
            suite = tmp / "suite"
            suite.mkdir()
            shutil.copy(HERE / "hidden" / "conftest.py", suite)
            for test_file in sorted(tests.glob("test_*.py")):
                shutil.copy(test_file, suite)
            (suite / "pytest.ini").write_text(INI, encoding="utf-8")
            cmd = [sys.executable, "-m", "pytest", "-c", str(suite / "pytest.ini"), "--rootdir", str(suite),
                   f"--junitxml={xml}", str(suite)]
            cwd = tmp
        proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=900)
        results: dict[str, tuple[str | None, bool]] = {}
        if xml.exists():
            for case in ET.parse(xml).getroot().iter("testcase"):
                name = f"{case.get('classname')}::{case.get('name')}"
                feature = None
                for prop in case.iter("property"):
                    if prop.get("name") == "feature":
                        feature = prop.get("value")
                bad = any(child.tag in ("failure", "error", "skipped") for child in case)
                results[name] = (feature, not bad)
        return proc.returncode, results, proc.stdout[-3000:]


def _check_map(features: dict, sessions: list[str], problems: list[str]) -> None:
    final = HERE / "reference" / sessions[-1]
    for fid, info in features.items():
        for key in ("title", "introduced", "changed_in", "files", "depends"):
            if key not in info:
                problems.append(f"map: {fid} has no {key}")
        if info.get("introduced") not in sessions:
            problems.append(f"map: {fid} introduced in unknown session {info.get('introduced')}")
            continue
        start = sessions.index(info["introduced"])
        for session in info.get("changed_in", []):
            if session not in sessions or sessions.index(session) <= start:
                problems.append(f"map: {fid} changed_in {session} is not after {info['introduced']}")
        for dep in info.get("depends", []):
            if dep not in features:
                problems.append(f"map: {fid} depends on unknown {dep}")
        for path in info.get("files", []):
            if not (final / path).exists():
                problems.append(f"map: {fid} file {path} missing from reference/{sessions[-1]}")


def main() -> int:
    spec = tomllib.loads((HERE / "features.toml").read_text(encoding="utf-8"))
    sessions = spec["sessions"]
    features = spec["features"]
    problems: list[str] = []
    _check_map(features, sessions, problems)
    for path in spec["shared"]["modules"]:
        if not (HERE / "reference" / sessions[-1] / path).exists():
            problems.append(f"map: shared module {path} missing")
    for session in sessions:
        if not (HERE / "sessions" / f"{session}.md").exists():
            problems.append(f"layout: sessions/{session}.md missing")

    rows = []
    code, own, _ = _pytest(HERE / "repo", None)
    if code != 0 or not own or not all(ok for _, ok in own.values()):
        problems.append("starter: repo/ own tests do not pass")
    code, res, _ = _pytest(HERE / "repo", HERE / "hidden" / sessions[0])
    starter_passed = sum(ok for _, ok in res.values())
    if code == 0 or (res and all(ok for _, ok in res.values())):
        problems.append(f"starter: repo/ passes hidden/{sessions[0]}")
    rows.append(("starter", sessions[0], f"{starter_passed}/{len(res)}", "-", "-", "fails as it should" if code != 0 else "PASSES"))

    for index, session in enumerate(sessions):
        ref = HERE / "reference" / session
        hidden = HERE / "hidden" / session
        code, own, _ = _pytest(ref, None)
        if code != 0 or not all(ok for _, ok in own.values()):
            problems.append(f"{session}: reference own tests fail")
        code, res, log = _pytest(ref, hidden)
        passed = sum(ok for _, ok in res.values())
        if code != 0 or not res or passed != len(res):
            problems.append(f"{session}: reference/{session} fails hidden/{session} ({passed}/{len(res)})\n{log}")
        seen = {feature for feature, _ in res.values()}
        for name, (feature, _) in res.items():
            if feature not in features:
                problems.append(f"{session}: {name} has unknown feature {feature}")
            elif sessions.index(features[feature]["introduced"]) > index:
                problems.append(f"{session}: {name} tests {feature}, which does not exist yet")
        for fid, info in features.items():
            if sessions.index(info["introduced"]) <= index and fid not in seen:
                problems.append(f"{session}: no hidden test for existing feature {fid}")
        prev_cell, changed_cell = "-", "-"
        if index:
            previous = HERE / "reference" / sessions[index - 1]
            _, old, _ = _pytest(previous, hidden)
            failing = [name for name, (_, ok) in old.items() if not ok]
            prev_cell = f"{len(failing)}/{len(old)} fail"
            if not failing:
                problems.append(f"{session}: reference/{sessions[index - 1]} passes all of hidden/{session}")
            failed_features = {old[name][0] for name in failing}
            must = [fid for fid, info in features.items() if session in info["changed_in"] or info["introduced"] == session]
            missing = [fid for fid in must if fid not in failed_features]
            changed = [fid for fid, info in features.items() if session in info["changed_in"]]
            changed_cell = ",".join(changed) or "none"
            if missing:
                problems.append(f"{session}: changed or new features not caught by reference/{sessions[index - 1]}: {missing}")
        status = "ok" if not [p for p in problems if p.startswith(session)] else "FAIL"
        rows.append((f"ref/{session}", session, f"{passed}/{len(res)}", prev_cell, changed_cell, status))

    header = ("repo", "hidden", "passed", "prev ref", "rules changed", "status")
    widths = [max(len(str(row[i])) for row in [header, *rows]) for i in range(len(header))]
    for row in [header, *rows]:
        print(" | ".join(str(cell).ljust(width) for cell, width in zip(row, widths)))
    print(f"features: {len(features)}")
    for problem in problems:
        print(f"PROBLEM: {problem}")
    print("OK" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
