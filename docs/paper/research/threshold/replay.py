"""Reproduce the portable startup decision and check the four submitted products."""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TOOL = HERE.parents[3] / "plugins/factory/bin/sstack"


def run(folder, *args, code=0):
    p = subprocess.run(args, cwd=folder, capture_output=True, text=True, timeout=30)
    if p.returncode != code:
        raise RuntimeError((args, p.returncode, p.stdout, p.stderr))
    return p.stdout.strip()


def command(folder, *args, code=0):
    return json.loads(run(folder, sys.executable, "-B", TOOL, *args, code=code))


def product(folder, task, name, stage):
    source = HERE / task / name
    for file in source.glob("*.py.src"):
        shutil.copyfile(file, folder / file.stem)
    run(folder, sys.executable, "-B", "-m", "unittest", "-q")
    return run(folder, sys.executable, "-IB", HERE / "product.py", task, folder, stage)


def exercise(root, row):
    task, name = row["task"], row["worker"]
    base = root / (name + "-base")
    base.mkdir()
    product(base, task, "", "before")
    run(base, "git", "init", "-q", "-b", "main")
    run(base, "git", "add", ".")
    run(base, "git", "commit", "-qm", "test: record product")
    command(base, "setup", "--portable", "--commit")
    assert command(base, "doctor")["healthy"]
    fresh = root / (name + "-fresh")
    run(root, "git", "clone", "--local", "-q", base, fresh)
    run(fresh, "git", "remote", "remove", "origin")
    assert command(fresh, "assignment")["faults"] == ["missing_file"]
    start = ("begin", "update", "--ask", "Update the rates", "--lane", "fast", "--session", "local")
    assert command(fresh, *start)["healthy"]
    state = base / ".factory"
    target = state / ("cache" if task == "A" else "runs")
    saved = root / (name + "-saved")
    target.rename(saved)
    target.write_bytes(b"preserve")
    fault, = command(base, "doctor")["faults"]
    assert fault["code"] == "blocked_directory" and not fault["repair"]
    assert command(base, "assignment")["runtime"] == "degraded"
    assert command(base, *start, code=1)["error"]["code"] == fault["code"]
    assert command(base, "repair")["remaining"] == [fault]
    assert target.read_bytes() == b"preserve" and not (state / "tickets/update").exists()
    target.rename(root / (name + "-preserved"))
    saved.rename(target)
    assert command(base, *start)["healthy"]
    print(task, name, product(base, task, name, "after"))
    print("Observed seconds through verification including preparation",
          round(float(row["setup_s"]) + float(row["verify_s"]), 2))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to replay the study.")
    for key in list(os.environ):
        if key.startswith(("GIT_", "CLAUDE_", "FACTORY_")):
            del os.environ[key]
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file",
                      GIT_AUTHOR_NAME="Replay", GIT_COMMITTER_NAME="Replay",
                      GIT_AUTHOR_EMAIL="replay@example.invalid", GIT_COMMITTER_EMAIL="replay@example.invalid")
    with tempfile.TemporaryDirectory() as tmp, (HERE / "results.csv").open(newline="") as entries:
        for item in csv.DictReader(entries):
            exercise(Path(tmp), item)
