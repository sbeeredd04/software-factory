"""Reproduce the two faulty drafts, the four repairs and the archived lookup's scope error."""
import csv
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "plugins/factory"))
from factory_cli import feature_select

LOOKUP = runpy.run_path(str(HERE / "lookup.py.src"))["preview"]
PROJECTS = {
    "A": ("dispatch", "labor", "badge", "labor.minutes 202/227"),
    "B": ("clocking", "review", "kiosk", "review.pages 91/234"),
}


def run(folder, *args, code=0):
    result = subprocess.run(args, cwd=folder, text=True, capture_output=True, timeout=20)
    if result.returncode != code:
        raise RuntimeError((args, result.returncode, result.stdout, result.stderr))
    return result.stdout + result.stderr


def commit(folder):
    run(folder, "git", "init", "-q")
    run(folder, "git", "add", ".")
    run(folder, "git", "-c", "user.name=Replay", "-c", "user.email=replay@example.invalid",
        "commit", "-qm", "test: record example")


def restore(folder, source, tests_only=False):
    for file in source.glob("*.src"):
        if file.name != "draft.py.src" and (not tests_only or file.name.startswith("test_")):
            shutil.copyfile(file, folder / file.stem)


def exercise(root, key, rows):
    target, reader, other, mismatch = PROJECTS[key]
    folder = root / key
    folder.mkdir()
    prefix = HERE / key
    restore(folder, prefix)
    commit(folder)
    check = [sys.executable, "-IB", HERE / "check.py", key]
    tests = [sys.executable, "-B", "-m", "unittest", "-q"]
    run(folder, *check, "base", folder)
    run(folder, *tests)
    changed = [target + ".py"]
    shutil.copyfile(prefix / "draft.py.src", folder / changed[0])
    run(folder, *tests)
    assert mismatch in run(folder, *check, "draft", folder, code=1)
    entries = json.loads((prefix / "map.json").read_text())["features"]
    graph = {row["id"]: {"reads": [], "writes": [], **row} for row in entries}
    reached = feature_select.select(graph, changed)
    assert reached["selected"] == [target] and not reached["unmatched"]
    hits = LOOKUP(folder, graph, changed, reached["reasons"])["matches"]
    assert hits == [{"feature": name, "path": name + ".py", "source": changed[0]}
                    for name in sorted([reader, other])]
    assert reached == feature_select.select(graph, changed)
    print(key, mismatch, "ordinary tests green, both imports found")
    for row in rows:
        name = row["worker"]
        work = root / name
        shutil.copytree(folder, work, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        restore(work, prefix / name, tests_only=True)
        red = run(work, *tests, code=1)
        assert "AssertionError" in red and f"test_{reader}." in red and "ERROR:" not in red
        restore(work, prefix / name)
        run(work, *check, "final", work)
        run(work, *tests)
        assert (work / (other + ".py")).read_bytes() == (folder / (other + ".py")).read_bytes()
        print(name, "regression detected, behavior restored")


def collision(root):
    # Only synthetic, temporary files. Preserves a failure of the rejected implementation.
    project = root / "outer"
    inner = project / "service"
    inner.mkdir(parents=True)
    (project / "reader.py").write_text("import changed\n")
    (inner / "reader.py").write_text("import stable\n")
    (inner / "changed.py").write_text("def value(): return 1\n")
    commit(project)
    result = LOOKUP(inner, {"desk": {"files": ["reader.py"]}}, ["changed.py"], {})
    assert result["matches"] == [{"feature": "desk", "path": "reader.py", "source": "changed.py"}]
    print("Rejected lookup reproduced a false match across project roots.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to run the replay.")
    for variable in list(os.environ):
        if variable.startswith("GIT_"):
            del os.environ[variable]
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="")
    with (HERE / "observations.csv").open(newline="") as stream:
        observations = list(csv.DictReader(stream))
    with tempfile.TemporaryDirectory() as tmp:
        for key in PROJECTS:
            rows = {r["preview"]: r for r in observations if r["project"] == key}
            assert set(rows) == {"ordinary", "imports"}
            exercise(Path(tmp), key, rows.values())
            for field in ("probe_s", "regression_s", "commit_s", "verified_s"):
                delta = sum(sign * (float(rows[arm][field]) + float(rows[arm]["setup_s"]))
                            for sign, arm in ((1, "imports"), (-1, "ordinary")))
                print(key, field, "lookup minus ordinary, seconds", f"{delta:+.2f}")
        collision(Path(tmp))
