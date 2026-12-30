"""Use the same fixed clock for new inputs. A clean fetch never imports local run state."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from marina import observe as clock

from versions import digest

read_trace = clock.read_trace
clock.HERE = HERE
checkout = clock.restart
setup = clock.prepare


def adapters(root, plugin):
    (root/"bin").mkdir()
    if plugin:
        for name in ("sstack","factory"):
            wrapper = root/"bin"/name
            shutil.copyfile(HERE/"timer.py", wrapper)
            wrapper.chmod(0o755)


def first(root, fixture, plugin):
    repo, base = setup(root, fixture, None)
    if plugin:
        def run(*args):
            return subprocess.check_output(args, cwd=repo, text=True).strip()
        run("git","switch","-q","main")
        cli=plugin/"bin/sstack"
        run(cli,"setup","--portable")
        run(cli,"config","set-checks","--test","python3 -m unittest")
        run(cli,"setup","--portable","--commit")
        health=json.loads(run(cli,"doctor"))
        assert health["healthy"] and health["profile"]=="portable"
        assert not (repo/".claude").exists() and not run("git","status","--porcelain")
        base=run("git","rev-parse","HEAD")
    adapters(root, plugin)
    return repo, base


def restart(root, first_root, plugin):
    repo, base = checkout(root, first_root, None)
    if plugin:
        def run(*args):
            return subprocess.check_output(args, cwd=repo, text=True).strip()
        run("git","switch","-q","main")
        cli = plugin/"bin/sstack"
        restored = json.loads(run(cli,"setup","--portable"))
        assert set(restored["created"]) <= {".factory/tickets/", ".factory/runs/", ".factory/cache/"}
        assert run("git","rev-parse","HEAD")==base and not run("git","status","--porcelain")
        assert json.loads(run(cli,"doctor"))["healthy"]
    adapters(root, plugin)
    return repo, base


def observe(work, phase, name):
    root = work / phase / name
    assert not root.exists()
    plugin = work / name if name != "pstack" else None
    if phase in ("second", "third"):
        previous="first" if phase=="second" else "second"
        repo, base = restart(root, work / previous / name, plugin)
        if phase=="third":
            shutil.copyfile(HERE/"third.md",root/"request.md")
    else:
        repo, base = first(root, HERE if phase == "first" else HERE / phase, plugin)
    src = work / name
    versions = json.loads((HERE / "versions.json").read_text())
    shutil.copytree(src, root / "workflow", ignore=shutil.ignore_patterns("__pycache__"))
    assert digest(root / "workflow") == versions[name]
    shutil.copyfile(HERE / "clock.py", root / "clock.py")
    limit = 120 if phase in ("second","third") else 240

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


if __name__=="__main__":
    observe(Path(sys.argv[1]).resolve(),*sys.argv[2:])
