"""Recheck the product snapshots. Temporary workspaces only, no host or network."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DATA = Path(__file__).resolve().parent
PYTHON = (sys.executable, "-B")


def apply(app, change):
    subprocess.run(["git", "apply", DATA / change], cwd=app, check=True)


def grade(app, *args):
    result = subprocess.run([*PYTHON, DATA / "check.py", app, *args],
                            capture_output=True, text=True, timeout=60)
    doc = json.loads(result.stdout)
    if result.returncode != int(bool(doc["failed"])) or set(doc["checks"]) != names:
        raise RuntimeError((app.name, result.stderr, doc["failures"]))
    return set(doc["failures"])


def check_files(arm, state, app):
    hashes = {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
              for f in app.iterdir() if f.is_file()}
    if hashes != record[arm]["snapshots"][state]:
        raise RuntimeError((arm, state, "product files differ"))


def check_stage(arm, stage, app, *args):
    lost = grade(app, *args)
    difference = lost ^ set(record[arm][stage])
    if difference:
        raise RuntimeError((arm, stage, sorted(difference)))
    print(f"{arm} {stage}: {len(names) - len(lost)}/{len(names)}", flush=True)
    if stage.startswith("offer-") and lost:
        raise RuntimeError("incomplete delivery")


def check_supplement(arm, stage, base, app):
    extra = record["supplement"]
    result = subprocess.run([*PYTHON, DATA / "compat.py", base, app],
                            capture_output=True, text=True, timeout=60)
    # Only the exact first-offer disclosure is an expected failing probe.
    if result.returncode != int(stage == "offer-1") or result.stdout.strip() != str(tuple(extra[stage])):
        raise RuntimeError((arm, stage, "compatibility", result.stdout, result.stderr))
    print(f"{arm} {stage} supplement ({extra['scope']}): {result.stdout.strip()}", flush=True)


def replay(arm, root):
    app = root / "app"
    app.mkdir()
    for source in (DATA / "base").iterdir():
        if source.suffix == ".txt":
            shutil.copyfile(source, app / source.stem)
    if arm == "mist":
        apply(app, "live.diff")
    check_files(arm, "base", app)
    base = shutil.copytree(app, root / "base")
    prior = root / "store"
    subprocess.run([*PYTHON, DATA / "check.py", base, "--seed", prior],
                   check=True, stdout=subprocess.DEVNULL)
    history = ["--prior", prior]
    check_stage(arm, "initial", base, *history)
    apply(app, "increment.diff")
    check_files(arm, "partial", app)
    check_stage(arm, "partial-old", app, *history, "--old")
    check_stage(arm, "partial-new", app, *history)
    for stage, patch in (("offer-1", arm + ".diff"), ("offer-2", arm + "-repair.diff")):
        apply(app, patch)
        check_files(arm, stage, app)
        check_stage(arm, stage, app, *history)
        check_supplement(arm, stage, base, app)
        subprocess.run([*PYTHON, "-m", "unittest", "-q", "test_survey"], cwd=app, check=True)
        subprocess.run([*PYTHON, DATA / "legacy.py", base, app], check=True)


if __name__ == "__main__":
    record = json.loads((DATA / "checks.json").read_text(encoding="utf-8"))
    names = set(record["checks"])
    for project in ("fern", "mist"):
        with tempfile.TemporaryDirectory() as directory:
            replay(project, Path(directory))
