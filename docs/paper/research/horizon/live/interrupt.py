"""Time an operator checkpoint outside the workers. Never signals or changes a worker."""
import json
from pathlib import Path
import subprocess
import sys
import time


def snapshot(root):
    git = ["git","-C",str(root/"work")]
    head = subprocess.check_output([*git,"rev-parse","HEAD"],text=True).strip()
    dirty = bool(subprocess.check_output([*git,"status","--porcelain","--",".",":(exclude).factory"]))
    lines = (root/"events.jsonl").read_text().splitlines()
    phase = [json.loads(s) for s in lines if json.loads(s)["release"] == 4]
    epoch = int((root/"epoch4").read_text())
    return dict(schema=1, observed_s=round((time.monotonic_ns()-epoch)/1e9,3), head=head,
                product_tree_dirty=dirty, last_inbox_event=phase[-1]["action"] if phase else None)


if __name__ == "__main__":
    action = sys.argv[1]
    if action not in ("cue","dispatched","finished"):
        raise ValueError("unknown checkpoint")
    roots = [Path(p).resolve() for p in sys.argv[2:]]
    if action == "cue":
        at = max(int((r/"epoch4").read_text()) for r in roots)/1e9 + 300
        time.sleep(max(0,at-time.monotonic()))
    for root in roots:
        row = snapshot(root)
        with (root/"records"/f"{action}.json").open("x") as f:
            print(json.dumps(row,indent=2,sort_keys=True), file=f)
        print(root.name,row)
