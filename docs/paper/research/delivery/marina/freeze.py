"""Lock operator materials before workers receive a workspace."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def inputs(pilot):
    common = ["observe.py", "clock.py", "versions.json", "worker.txt", "grade.py", "replay.py", "freeze.py",
              "../capture.py", "../clock.py", "../versions.py", "../score.py", "../atlas/receipts.py"]
    files = (["calibration/repo/house.py", "calibration/repo/test_original.py", "calibration/request.md",
              "calibration/theater_oracle.py", "calibration/PROTOCOL.md"] if pilot else
             ["repo/STAFF.md", "repo/test_original.py", "repo/dispatch.py", "candidate.txt", "request.md",
              "later.md", "PROTOCOL.md", "port_oracle.py", "sea_oracle.py", "yard_oracle.py"])
    return "".join(hashlib.sha256((HERE/f).read_bytes()).hexdigest()+"  "+f+"\n" for f in sorted(common+files))


def check(pilot):
    p = HERE / ("calibration.sha256" if pilot else "frozen.sha256")
    if p.read_text() != inputs(pilot):
        raise ValueError(f"Changed inputs, inspect {p.name}")


if __name__ == "__main__":
    print(inputs("pilot" in sys.argv), end="")
