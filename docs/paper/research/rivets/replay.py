"""Check the saved observations, then independently rerun the released application."""

import csv
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def records(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def replay():
    starts, offers = records("starts.csv"), records("offers.csv")
    arms = ["dry", "rain", "mist"]
    require([o["arm"] for o in offers] == arms, "Incomplete release record")
    require(len({o["tree"] for o in offers}) == 1, "Release trees differ")
    require({s["arm"] for s in starts} == set(arms), "Unknown or missing check records")
    offsets = [float(o["offset"]) for o in offers]
    require(all(math.isfinite(t) for t in offsets) and min(offsets) == 0, "Invalid launch offsets")
    for o in offers:
        arm = o["arm"]
        require(o["verified"] == o["sealed"] == o["fresh"], f"{arm}: revision mismatch")
        require(o["before"] == o["after"], f"{arm}: protected state changed")
        times = [float(o[key]) for key in (
            "verify_start", "verify_end", "seal_start", "seal_end",
            "extra_release_end", "last_return", "joined",
        )]
        require(all(math.isfinite(t) and t > 0 for t in times) and times == sorted(times), f"{arm}: inconsistent times")
        checks = [s for s in starts if s["arm"] == arm]
        seconds = [float(s["seconds"]) for s in checks]
        require(all(math.isfinite(t) for t in seconds) and seconds == sorted(seconds),
                f"{arm}: inconsistent start order")
        manual = [s for s in checks if s["phase"] == "adhoc"]
        formal = [s for s in checks if s["phase"] == "verify"]
        require([s["phase"] for s in checks] == ["freeze"] + ["adhoc"] * len(manual) + ["verify"] * 6,
                f"{arm}: unexpected starts")
        require(float(checks[0]["seconds"]) < 0 and
                all(0 < float(s["seconds"]) < times[0] for s in manual), f"{arm}: misplaced probe")
        expected = ["test_cartons"] * 2 + ["test_app", "test_app.py", "test_app.py", "test_app"]
        require([s["target"] for s in formal] == expected, f"{arm}: unexpected test command")
        require(all(times[0] <= float(s["seconds"]) <= times[1] and
                    s["checkout"] == o["checkout"] for s in formal), f"{arm}: check outside verification")
        print(f"{arm}: {o['checkout']}, formal starts {len(formal)}, ad hoc starts {len(manual)}, "
              f"sealed at {o['seal_end']} s", flush=True)
    for field, label in (("seal_end", "seal"), ("joined", "join")):
        end = max(float(o["offset"]) + float(o[field]) for o in offers)
        print(f"First launch through last {label}: {end:.3f} s", flush=True)
    return subprocess.call([sys.executable, "-IB", ROOT / "product" / "product.py"])


if __name__ == "__main__":
    sys.exit(replay())
