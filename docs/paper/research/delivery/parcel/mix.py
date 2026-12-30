"""Recompute counts without each service family, using only retained identities."""
from collections import Counter
import json
from pathlib import Path


def analyze(data):
    retained = {}
    batches = {}
    capacity = None
    for arm, phases in data["arms"].items():
        order = ["calibration"] if "calibration" in phases else ["first", "second", "third"]
        active = None
        for phase in order:
            row = phases[phase]
            if not (row["eligible"] and row["timely"]):
                raise ValueError("Invalid deadline")
            previous = set()
            additions = []
            for tick in row["timeline"]:
                score = data["scores"][tick["source"]]
                names = set(score["reports"])
                if len(names) != tick["count"] or any("_" not in k for k in names):
                    raise ValueError("Expected distinct, family-prefixed report names")
                if score["eligible"]:
                    if capacity is None:
                        capacity = score["operations"]
                    if capacity != score["operations"]:
                        raise ValueError("Different workload sizes")
                additions.append((len(names-previous), tick["ns"]))
                previous = names
            if active is None:
                value, neg_time = max((count, -t) for count, t in additions)
                batches[arm] = {"reports": value, "first_observed_ns": -neg_time}
                active = previous
            else:
                active = active & previous
        retained[arm] = active
    families = sorted({k.split("_",1)[0] for names in retained.values() for k in names})
    report = {}
    for arm, names in retained.items():
        counts = Counter(k.split("_",1)[0] for k in names)
        report[arm] = dict(total=len(names), by_family={k:counts[k] for k in families},
                           without={k:len(names)-counts[k] for k in families},
                           largest_first_window_addition=batches[arm])
    return dict(schema=1, operations=capacity, arms=report,
                common=len(set.intersection(*retained.values())))


if __name__ == "__main__":
    directory = Path(__file__).resolve().parent
    names = ["calibration", "expanded/calibration", "deep/calibration", "."]
    print(json.dumps({k:analyze(json.loads((directory/k/"results.json").read_text())) for k in names},
                     indent=2, sort_keys=True))
