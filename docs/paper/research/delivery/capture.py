"""Observe committed revisions from outside each worker's checkout."""
import argparse
import json
import shutil
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUDGET = 240


def prepare(root, fixture, plugin):
    repo = root / "repo"
    shutil.copytree(fixture / "repo", repo, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(HERE / "clock.py", root)
    shutil.copy(fixture / "request.md", root)

    def run(*args):
        return subprocess.check_output(args, cwd=repo, text=True).strip()

    run("git", "init", "-qb", "main")
    for key, value in [("user.name", "bench"), ("user.email", "bench@example.invalid"),
                       ("commit.gpgsign", "false")]:
        run("git", "config", key, value)
    (repo / ".gitignore").write_text("__pycache__/\n")
    run("git", "add", ".")
    run("git", "commit", "-qm", "Initial product")
    run("python3", "-m", "unittest")
    if plugin:
        cli = plugin.resolve() / "bin" / "factory"
        run(cli, "setup")
        run(cli, "config", "set-checks", "--test", "python3 -m unittest")
        run(cli, "setup", "--commit")
        if not json.loads(run(cli, "doctor"))["healthy"]:
            raise RuntimeError("Unhealthy setup")
    else:
        run("git", "switch", "-qc", "work")
    if run("git", "status", "--porcelain"):
        raise RuntimeError("Dirty checkout")
    return repo, run("git", "rev-parse", "HEAD")


def record(root, repo, base):
    traces = root / "observations.jsonl"
    def emit(**row):
        with traces.open("a") as out:
            print(json.dumps({"schema": 1, **row}, sort_keys=True), file=out, flush=True)
        print(root.name, row, flush=True)
    emit(base=base)
    clock = root / "clock.json"
    limit = time.monotonic() + 1200
    while time.monotonic() < limit:
        if clock.exists() and clock.stat().st_size:
            break
        time.sleep(.05)
    else:
        raise TimeoutError("No launch")
    start = json.loads(clock.read_text())["start_ns"] - time.time_ns() + time.monotonic_ns()
    previous = base
    last = gap = 0
    while True:
        result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True)
        tick = time.monotonic_ns() - start
        if not result.returncode:
            gap = max(gap, tick - last)
            if tick > BUDGET * 10**9:
                break
            last = tick
            head = result.stdout.strip()
            if head != previous:
                emit(ns=tick, head=head)
                previous = head
        time.sleep(.19)
    emit(limit_s=BUDGET, max_gap_ns=gap, final=previous)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path, help="new isolated directory")
    p.add_argument("product")
    p.add_argument("--factory", type=Path, help="sstack core plugin folder, omit for pstack")
    args = p.parse_args()
    root = args.root.resolve()
    record(root, *prepare(root, HERE / "fixtures" / args.product, args.factory))
