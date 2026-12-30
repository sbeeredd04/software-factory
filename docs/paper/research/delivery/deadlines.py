"""Integrate saved delivery scores over every common deadline, without running workers."""
import json
from fractions import Fraction
from itertools import pairwise
from pathlib import Path

HERE = Path(__file__).resolve().parent
SECOND = 10**9
HORIZON = 240 * SECOND


def validate(run, horizon):
    gap = run["max_gap_ns"]
    if type(gap) is not int or gap < 0:
        raise ValueError("Invalid observation gap")
    previous = 0
    for event in run["observations"]:
        t, credit = event["ns"], event["credit"]
        if type(t) is not int or not previous <= t <= horizon:
            raise ValueError("Unordered or invalid observation time")
        if type(credit) is not int or not 0 <= credit <= event["total"]:
            raise ValueError("Invalid credit")
        previous = t


def scores(run, deadline):
    """Return the recorded score and the extrema if each event may move one gap earlier."""
    observed = low = high = 0
    for event in run["observations"]:
        if event["ns"] <= deadline:
            observed = low = high = event["credit"]
        elif event["ns"] - run["max_gap_ns"] <= deadline:
            # Any prefix of the remaining eligible events could also have arrived.
            low = min(low, event["credit"])
            high = max(high, event["credit"])
        else:
            break
    return observed, low, high


def jump_area(run, horizon):
    """Independent check using changes in credit, including any regressions."""
    previous = area = 0
    for event in run["observations"]:
        area += (event["credit"] - previous) * (horizon - event["ns"])
        previous = event["credit"]
    return area


def result(difference):
    return "win" if difference > 0 else "loss" if difference < 0 else "tie"


def record(summary, start, end, label):
    summary["durations_ns"][label] += end - start
    intervals = summary["intervals"]
    if intervals and intervals[-1]["result"] == label:
        intervals[-1]["end_ns"] = end
    else:
        intervals.append({"start_ns": start, "end_ns": end, "result": label})


def compare(arms, horizon=HORIZON):
    """Each arm has a list of separately timed runs evaluated at the same elapsed time."""
    if type(horizon) is not int or horizon <= 0:
        raise ValueError("Invalid horizon")
    points = {0, horizon}
    for runs in arms.values():
        for run in runs:
            validate(run, horizon)
            for event in run["observations"]:
                points.add(event["ns"])
                points.add(max(0, event["ns"] - run["max_gap_ns"]))

    areas = {name: [0, 0, 0] for name in arms}
    observed = {"durations_ns": dict.fromkeys(("win", "tie", "loss"), 0), "intervals": []}
    one_gap = {"durations_ns": {**observed["durations_ns"], "ambiguous": 0}, "intervals": []}
    for start, end in pairwise(sorted(points)):
        totals = {}
        for name, runs in arms.items():
            samples = [scores(run, start) for run in runs]
            totals[name] = tuple(sum(column) for column in zip(*samples, strict=True))
            for i, count in enumerate(totals[name]):
                areas[name][i] += count * (end - start)
        s, s_low, s_high = totals["sstack"]
        p, p_low, p_high = totals["pstack"]
        record(observed, start, end, result(s - p))
        worst, best = result(s_low - p_high), result(s_high - p_low)
        record(one_gap, start, end, worst if worst == best else "ambiguous")

    output = {}
    for name, (area, low, high) in areas.items():
        if area != sum(jump_area(run, horizon) for run in arms[name]):
            raise ValueError("Step integral disagrees with signed changes in credit")
        output[name] = {
            "area_capability_ns": area,
            "uniform_mean": float(round(Fraction(area, horizon), 9)),
            "low_area_capability_ns": low,
            "high_area_capability_ns": high,
        }
    return {"arms": output, "observed": observed, "one_gap": one_gap}


def study():
    separate = json.loads((HERE / "results.json").read_text())
    bundle = json.loads((HERE / "overload.json").read_text())
    products = separate["products"]
    names = ("rental", "dispatch", "kiosk")
    if set(products) != set(names) or bundle["products"] != list(names):
        raise ValueError("Unexpected product set")
    for group in [*products.values(), bundle["arms"]]:
        for run in group.values():
            validate(run, HORIZON)
            if [scores(run, t * SECOND)[0] for t in separate["seconds"]] != run["scores"]:
                raise ValueError("Recorded checkpoints disagree with observations")

    def combined(items, arms):
        return compare({arm: [products[item][arm] for item in items] for arm in arms})

    original = ("sstack", "pstack")
    matched = (*original, "candidate")
    groups = {
        "rental": combined(["rental"], original),
        "dispatch": combined(["dispatch"], matched),
        "kiosk": combined(["kiosk"], matched),
        "dispatch_kiosk": combined(["dispatch", "kiosk"], matched),
        "separate_all": combined(names, original),
        "overload": compare({arm: [run] for arm, run in bundle["arms"].items()}),
    }
    return {"schema": 1, "horizon_ns": HORIZON, "groups": groups}


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True))
