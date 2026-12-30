"""Hash operator inputs separately for the capacity pilot and matched comparison."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def encode(pilot):
    shared = ["clock.py","trial.py","observe.py","replay.py","worker.txt","timer.py","versions.json",
              "freeze.py","pilot.py","score_run.py","../marina/replay.py","../marina/observe.py","../atlas/receipts.py",
              "../capture.py","../clock.py","../versions.py","../score.py"]
    files = (["calibration/"+x for x in ("repo/channel.py","repo/test_original.py","request.md",
             "mill_oracle.py","PROTOCOL.md")] if pilot else
             ["repo/STAFF.md","repo/bikes.py","repo/test_original.py","station_oracle.py",
              "member_oracle.py","routes_oracle.py","request.md","third.md","assess.py","history.py","later.md","proposal.patch",
              "PROTOCOL.md","grade.py","rebuild.py","calibration.sha256"])
    return "".join(hashlib.sha256((HERE/path).read_bytes()).hexdigest()+"  "+path+"\n" for path in sorted(shared+files))


def check(pilot):
    if encode(pilot) != (HERE/("calibration.sha256" if pilot else "frozen.sha256")).read_text():
        raise ValueError("operator files changed")


if __name__=="__main__":
    print(encode("--pilot" in sys.argv),end="")
