"""Fresh projects, one timed session per checkout. No worker launcher."""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from capture import prepare
from versions import digest


def workflows(work, core, pinned):
    upstream = json.loads((HERE.parent / "versions.json").read_text())
    assert digest(pinned) == upstream["pstack"]
    versions = dict(schema=1, pstack_upstream=upstream["pstack_upstream"])
    for name in ["prior", "pstack", "candidate"]:
        tree = work / name
        shutil.copytree(pinned if name == "pstack" else core, tree,
                        ignore=shutil.ignore_patterns(".git", "__pycache__"))
        if name == "candidate":
            entry = tree / "skills/start/SKILL.md"
            before = entry.read_text()
            assert before.count("# Start\n\n") == 1
            entry.write_text(before.replace("# Start\n", "# Start\n" + (HERE / "candidate.txt").read_text()))
        versions[name] = digest(tree)
    assert versions["prior"] != versions["candidate"]
    (work / "versions.json").write_text(json.dumps(versions, indent=2, sort_keys=True) + "\n")


def read_trace(root):
    rows = [json.loads(line) for line in (root / "trace.jsonl").read_text().splitlines()]
    if "final" not in rows[-1]:
        raise ValueError("missing endpoint")
    return rows


def restart(root, first, plugin):
    chosen = read_trace(first)[-1]["final"]
    repo = root / "repo"
    repo.mkdir(parents=True)
    def run(*args):
        return subprocess.check_output(args, cwd=repo, text=True).strip()
    run("git", "init", "-qb", "main")
    for key, value in (("user.name", "bench"), ("user.email", "bench@example.invalid"),
                       ("commit.gpgsign", "false")):
        run("git", "config", key, value)
    run("git", "fetch", "-q", "--no-tags", str(first / "repo"), chosen)
    run("git", "checkout", "-q", "-B", "main", chosen)
    assert not run("git", "remote") and not run("git", "status", "--porcelain")
    if plugin:
        assert json.loads(run(plugin / "bin/sstack", "doctor"))["healthy"]
    else:
        run("git", "switch", "-qc", "work")
    shutil.copyfile(HERE / "later.md", root / "request.md")
    return repo, chosen


def observe(work, phase, name):
    root = work / phase / name
    assert not root.exists()
    plugin = work / name if name != "pstack" else None
    if phase == "second":
        repo, base = restart(root, work / "first" / name, plugin)
    else:
        repo, base = prepare(root, HERE if phase == "first" else HERE / phase, plugin)
    src = work / name
    versions = json.loads((HERE / "versions.json").read_text())
    shutil.copytree(src, root / "workflow", ignore=shutil.ignore_patterns("__pycache__"))
    assert digest(root / "workflow") == versions[name]
    shutil.copyfile(HERE / "clock.py", root / "clock.py")
    limit = 120 if phase == "second" else 240

    def emit(**kw):
        with (root / "trace.jsonl").open("a") as f:
            print(json.dumps({"schema": 1, **kw}, sort_keys=True), file=f)

    emit(base=base)
    print("Prepared", name, phase, flush=True)
    wait = time.monotonic() + 900
    while not (root / "ready").exists():
        if time.monotonic() > wait:
            raise TimeoutError("No worker")
        time.sleep(.015)
    start = time.monotonic_ns()
    emit(wall_ns=time.time_ns())
    temp = root / "epoch.tmp"
    temp.write_text(f"{start} {limit}")
    temp.rename(root / "epoch")
    last = gap = 0
    previous = base
    while True:
        git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True)
        tick = time.monotonic_ns() - start
        if tick > limit * 10**9:
            gap = max(gap, tick - last)
            break
        if not git.returncode:
            gap = max(gap, tick - last)
            last = tick
            head = git.stdout.strip()
            if head != previous:
                emit(head=head, ns=tick)
                previous = head
        time.sleep(.15)
    emit(max_gap_ns=gap, final=previous, limit_s=limit)


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        workflows(*(Path(s).resolve() for s in sys.argv[2:]))
    else:
        observe(Path(sys.argv[1]).resolve(), *sys.argv[2:])
