"""Replay an issue and a duplicate through the real desk, reading the simulated printer."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

DESK = Path(__file__).resolve().parents[1] / "desk.py"


def replay():
    with TemporaryDirectory() as folder:
        printer = Path(folder) / "printer.txt"
        failed = False
        for case, expected in (("first", "issued R7\n"), ("repeat", "duplicate R7\n")):
            reply = subprocess.run([sys.executable, "-B", str(DESK), "R7"], cwd=folder,
                                   capture_output=True, text=True, timeout=5, check=True)
            slips = printer.read_text() if printer.exists() else ""
            ok = (reply.stdout, slips) == (expected, "R7\n")
            print(case, "pass" if ok else "fail", "reply", repr(reply.stdout), "printer", repr(slips))
            failed |= not ok
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(replay())
