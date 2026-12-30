"""Display the monotonic time used by the independent observer."""
from pathlib import Path
import time

root = Path(__file__).resolve().parent
(root / "ready").touch()
while not (root / "epoch").exists():
    time.sleep(0.01)
start, seconds = map(int, (root / "epoch").read_text().split())
print("Elapsed %.2f s. Deadline %s s." % ((time.monotonic_ns() - start) / 1e9, seconds))
