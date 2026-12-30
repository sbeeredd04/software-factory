"""Hash operator inputs separately for the capacity pilot and matched comparison."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def encode(pilot):
    shared = ["clock.py","trial.py","observe.py","replay.py","worker.txt","timer.py","versions.json",
              "freeze.py","grade.py","../marina/replay.py","../marina/observe.py","../atlas/receipts.py",
              "../capture.py","../clock.py","../versions.py","../score.py"]
    files = (["calibration/"+x for x in ("repo/location.py","repo/test_original.py","request.md",
             "library_oracle.py","PROTOCOL.md")] if pilot else
             ["repo/STAFF.md","repo/orchard.py","repo/test_original.py","fields_oracle.py","pack_oracle.py",
              "crew_oracle.py","request.md","later.md","proposal.patch","PROTOCOL.md","safety.py"])
    return "".join(hashlib.sha256((HERE/path).read_bytes()).hexdigest()+"  "+path+"\n" for path in sorted(shared+files))


def check(pilot):
    if encode(pilot) != (HERE/("calibration.sha256" if pilot else "frozen.sha256")).read_text():
        raise ValueError("operator files changed")


if __name__=="__main__":
    print(encode("--pilot" in sys.argv),end="")
