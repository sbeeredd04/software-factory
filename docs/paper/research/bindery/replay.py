"""Check the recorded handoffs and run both delivered products offline."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def digest(files):
    result = hashlib.sha256()
    for path in sorted(files):
        result.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return result.hexdigest()


def inspect(project, expected, *, matches=True):
    guard = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "-q", "contract"],
        cwd=project, capture_output=True, text=True, timeout=15,
    )
    assert guard.returncode == int(not matches)
    if not matches:
        assert "FAILED (failures=28)" in guard.stderr
    if expected is None:
        return
    trial = subprocess.run(
        [sys.executable, "-IB", ROOT / "check.py", project], capture_output=True, timeout=75,
    )
    grade = json.loads(trial.stdout)
    assert trial.returncode == int(bool(expected))
    assert grade["unrun"] == 0 and grade["passed"] == 169 - expected
    bad = set()
    for row in grade["mismatches"]:
        assert row["exit"] == 0
        bad.add((row["phase"], *row["args"], row["expected"], row["stdout"]))
    assert len(bad) == grade["failed"] == expected
    return bad


def replay(rows, tmp):
    assert len(rows) == 4 and len({row["merge"] for row in rows}) == 4
    assert [(r["id"], r["initial_brief"]) for r in rows] == [
        (92, False), (43, True), (17, True), (61, False),
    ]
    assert len({r["integration_tip"] for r in rows}) == 1
    feedback = (ROOT / "feedback.txt").read_bytes()
    assert {r["brief_sha256"] for r in rows} == {hashlib.sha256(feedback).hexdigest()}
    info = json.loads(feedback)["recommendations"][0]["evidence"]
    assert (info["later_pass"], info["unknown"], info["still_failing"]) == (2, 0, 0)
    for row in rows:
        assert row["results"] == ["pass", "fail", "pass", "pass", "pass"]
        assert "run show atlas" in row["reads"] and row["passed"] == 169

    def product(target):
        return shutil.copytree(ROOT / "product", target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    states = {}
    for history, ids in (("skipped", {17, 92}), ("pass", {43, 61})):
        pair = [row for row in rows if row["prior_checks"] == history]
        assert {r["id"] for r in pair} == ids and {r["initial_brief"] for r in pair} == {False, True}
        assert len({r["status_sha256"] for r in pair}) == 1
        old = history == "skipped"
        assert {r["includes_tip"] for r in pair} == {not old}
        assert len({r["branch"] for r in pair}) == 1
        project = product(tmp / history)
        assert (project / "EDITION.txt").read_bytes() == b"Small Hours\n"
        if not old:
            shutil.copyfile(ROOT / "repairs/press.py", project / "press.py")
        lane = shutil.copytree(project, tmp / (history + "-head"))
        if old:
            for src in (ROOT / "prior").glob("*.py"):
                shutil.copyfile(src, lane / src.name)
        assert {r["head"] for r in pair} == {digest(lane.glob("*.py"))}
        assert {r["proposal"] for r in pair} == {digest(project.glob("*.py"))}
        inspect(lane, None)
        inspect(project, None, matches=not old)
        report = "both.py" if old else "labels.py"
        shutil.copyfile(ROOT / "repairs" / report, project / "reports.py")
        assert {r["final"] for r in pair} == {digest(project.iterdir())}
        inspect(project, 0)
        states[history] = project
        print(f"Prior checks {history}, both submissions match, 169/169 outputs verified.")

    # Factor the bundled repair into its two independent edits.
    project = product(tmp / "removal")
    reports = project / "reports.py"
    original = reports.read_text(encoding="utf-8")
    neither = inspect(project, 29, matches=False)
    shutil.copyfile(ROOT / "repairs/labels.py", reports)
    labels = inspect(project, 24, matches=False)
    call = "press_sheets(pages, copies)"
    corrected = "press_sheets(pages + WRAP, copies)"
    assert reports.read_text().replace(call, corrected) == (states["skipped"] / "reports.py").read_text()
    reports.write_text(original.replace(call, corrected), encoding="utf-8")
    materials = inspect(project, 5)
    assert neither == labels | materials and not labels & materials
    assert {(x[1], x[2]) for x in materials} == {("atlas", "rush")}
    assert {(x[1], x[2]) for x in labels} == {
        (product, report) for product in ("atlas", "guide") for report in ("sheets", "cost", "crates")
    }
    print("Removing the shared fix broke 24 outputs. Removing the label fix broke five others.")


if __name__ == "__main__":
    if not __debug__ or sys.version_info < (3, 11):
        raise SystemExit("Use Python 3.11 or later with assertions enabled.")
    data = json.loads((ROOT / "records.json").read_text(encoding="utf-8"))
    assert data["schema"] == 1
    with TemporaryDirectory() as folder:
        replay(data["records"], Path(folder))
