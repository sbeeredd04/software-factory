"""Check whether a 240-second pilot or live workload ran out of scored work."""

import argparse
import json
from pathlib import Path

WINDOW_NS = 240_000_000_000


def inspect(data, phase):
    expected = {"prior", "pstack"} if phase == "calibration" else {"prior", "pstack", "candidate"}
    if set(data["arms"]) != expected:
        raise ValueError("Missing or unexpected workflows")
    capacity = None
    observations = {}
    for name, phases in data["arms"].items():
        row = phases[phase]
        ticks = row["timeline"]
        if not (ticks and row["eligible"] and row["timely"] and 0 < row["gap_ns"] <= 2_000_000_000):
            raise ValueError(f"{name} lacks a valid timed result")
        if ticks[0]["ns"] != 0 or ticks[0]["count"] or ticks[-1]["count"] != row["count"]:
            raise ValueError(f"{name} has inconsistent start or finish")
        previous, peak, first_full = -1, 0, None
        for tick in ticks:
            if not previous < tick["ns"] <= WINDOW_NS:
                raise ValueError(f"{name} has a sample outside the clock or out of order")
            previous = tick["ns"]
            score = data["scores"][tick["source"]]
            count = len(set(score["reports"]))
            if count != tick["count"] or (count and not score["eligible"]):
                raise ValueError(f"{name} has an inconsistent score")
            if not score["eligible"]:
                continue
            if capacity is None:
                capacity = score["operations"]
            if not capacity or capacity != score["operations"] or count > capacity:
                raise ValueError("Workload sizes differ or a score exceeds capacity")
            peak = max(peak, count)
            if count == capacity and first_full is None:
                first_full = previous
        if not data["scores"][ticks[-1]["source"]]["eligible"]:
            raise ValueError(f"{name} lacks a passing final snapshot")
        observations[name] = dict(peak=peak, first_full_ns=first_full, unused_at_peak=capacity - peak)
    return {
        "schema": 1,
        "phase": phase,
        "operations": capacity,
        "arms": observations,
        "room_in_every_arm": all(row["unused_at_peak"] > 0 for row in observations.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["calibration", "first"])
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    report = inspect(json.loads(args.results.read_text()), args.phase)
    print(json.dumps(report, sort_keys=True, indent=2))
    raise SystemExit(0 if report["room_in_every_arm"] else 1)
