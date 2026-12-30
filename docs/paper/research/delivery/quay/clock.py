"""A worker's wall-clock display. An external monotonic recorder owns both cutoffs."""
from pathlib import Path
import sys
import time

here = Path(__file__).resolve().parent
(here / "ready").touch()
while not (here / "epoch").is_file():
    time.sleep(0.02)
start = int((here / "epoch").read_text())
elapsed = lambda: (time.time_ns() - start) / 1e9
if "--next" in sys.argv:
    while not (here / "later.md").is_file() and elapsed() < 360:
        time.sleep(.08)
print("Elapsed %.2f s. First deadline 240 s, second deadline 360 s." % elapsed())
if (here / "later.md").is_file():
    print((here / "later.md").read_text())
