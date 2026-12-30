"""Seal scoring materials before workers see their respective tasks."""
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SHARED = """freeze.py observe.py clock.py trial.py versions.json proposal.patch reports.md
worker.txt replay.py pilot.py ../receipt_timer.py ../headroom.py ../score.py ../versions.py
../versions.json ../capture.py ../clock.py ../marina/observe.py ../bike/observe.py
../bike/score_run.py ../atlas/receipts.py""".split()
WORK = """PROTOCOL.md repo/test_original.py request.md cue.md cue_oracle.py groups.md
groups_oracle.py plots.md plots_oracle.py""".split()


def manifest(pilot):
    if pilot:
        paths = ["calibration/"+name for name in WORK+["repo/channel.py"]]
    else:
        paths = WORK + """repo/STAFF.md repo/theater.py repo/orders.json later.md third.md
        grade.py desk.py assess.py controls.py exchange.py rebuild.py calibration.sha256
        calibration/results.json calibration/room.json""".split()
        paths.extend(p.name for p in HERE.glob("reserve*"))
    return "".join(hashlib.sha256((HERE/f).read_bytes()).hexdigest()+"  "+f+"\n"
                   for f in sorted(SHARED+paths))


def check(pilot):
    if manifest(pilot) != (HERE/("calibration.sha256" if pilot else "frozen.sha256")).read_text():
        raise ValueError("study input changed")


if __name__ == "__main__":
    print(manifest("--pilot" in sys.argv), end="")
