"""Separate input manifests for the sizing run and the live comparison."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def encode(pilot):
    shared = ["clock.py", "trial.py", "observe.py", "replay.py", "worker.txt", "timer.py",
              "versions.json", "freeze.py", "pilot.py", "proposal.patch", "instructions.md",
              "../bike/score_run.py", "../bike/observe.py", "../marina/observe.py",
              "../atlas/receipts.py", "../capture.py", "../clock.py", "../versions.py",
              "../score.py", "../headroom.py", "../versions.json"]
    task = ["request.md", "PROTOCOL.md", "repo/test_original.py"]
    for group in ("line", "rate", "grid"):
        task.extend([group+".md", group+"_oracle.py"])
    files = (["calibration/"+x for x in task+["repo/channel.py"]] if pilot else
             task+["repo/STAFF.md", "repo/parcels.py", "later.md", "third.md", "assess.py",
                   "controls.py", "grade.py", "dispatch_oracle.py", "rebuild.py",
                   "calibration.sha256", "calibration/results.json", "calibration/room.json"])
    return "".join(hashlib.sha256((HERE/path).read_bytes()).hexdigest()+"  "+path+"\n"
                   for path in sorted(shared+files))


def check(pilot):
    if encode(pilot) != (HERE/("calibration.sha256" if pilot else "frozen.sha256")).read_text():
        raise ValueError("operator files changed")


if __name__ == "__main__":
    print(encode("--pilot" in sys.argv), end="")
