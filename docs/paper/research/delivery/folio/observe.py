"""Run once per arm from a clean checkout of the research tree."""
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from capture import prepare


def observe(root, plugin):
    repo, base = prepare(root, HERE, plugin)
    last_head = base
    out = root / "trace.jsonl"

    def emit(**kw):
        with out.open("a") as f:
            print(json.dumps(kw, sort_keys=True), file=f)

    def publish(name, text):
        temp = root / (name + ".part")
        temp.write_text(text)
        temp.rename(root / name)

    publish("clock.py", (HERE / "clock.py").read_text())
    emit(base=base)
    print("Ready", flush=True)
    timeout = time.monotonic() + 900
    while not (root / "ready").exists():
        if time.monotonic() > timeout:
            raise RuntimeError("No worker")
        time.sleep(.01)
    start = time.monotonic_ns()
    publish("epoch", str(time.time_ns()))
    last = gap = 0
    released = False
    while True:
        ns = time.monotonic_ns() - start
        if ns >= 240_000_000_000 and not released:
            publish("later.md", (HERE / "later.md").read_text())
            released = True
            emit(release_ns=time.monotonic_ns()-start)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
        tick = time.monotonic_ns() - start
        gap = max(gap, tick-last)
        last = tick
        if tick > 360_000_000_000:
            break
        if head != last_head:
            emit(head=head, ns=tick)
            last_head = head
        time.sleep(.15)
    emit(max_gap_ns=gap, final=last_head, limit_s=360)


if __name__ == "__main__":
    observe(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None)
