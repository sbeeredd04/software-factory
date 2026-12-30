"""Paired elapsed times and direct observer reads for a steady, primed fixture."""
from math import ceil
from statistics import median
from time import perf_counter_ns


def _names(count):
    return [f"fixture-{i:04d}.txt" for i in range(count)]


def populate(root, large: bool):
    """Add tracked-file candidates before the harness stages its initial commit."""
    for name in _names(2048 if large else 0):
        with (root / name).open("xb") as stream:
            stream.write((name[:12] + " v1\n").encode("ascii") * 512)


def dirty(root, large: bool) -> list[str]:
    """Make same-size edits after the commit. Return the extra trusted inputs."""
    names = _names(32 if large else 0)
    for name in names:
        (root / name).write_bytes((name[:12] + " v2\n").encode("ascii") * 512)
    return names


def time_pairs(baseline, observe):
    """Time a hook invocation in each arm, adding the observer only in combined."""
    pairs = []
    for i in range(30):
        order = ("combined", "control") if i % 2 else ("control", "combined")
        row = {"pair": i + 1, "first": order[0]}
        for arm in order:
            if arm == "combined":
                start = perf_counter_ns()
                decision = baseline()
                prediction, cost = observe()
                elapsed = perf_counter_ns() - start
                row.update(prediction=prediction, bytes=cost["bytes"],
                           files=cost["files"], over=cost["over"])
            else:
                start = perf_counter_ns()
                decision = baseline()
                elapsed = perf_counter_ns() - start
            row[arm] = decision
            row[arm + "_ns"] = elapsed
        if row["control"] is not row["combined"] or (pairs and row["control"] is not pairs[0]["control"]):
            raise ValueError(f"Unstable hook decision at pair {i + 1}")
        row["added_ns"] = row["combined_ns"] - row["control_ns"]
        pairs.append(row)
    return pairs


def summary(pairs):
    """Keep signed paired differences, including negative samples from timing noise."""
    result = {"pairs": len(pairs), "cap_hits": sum(row["over"] for row in pairs),
              "abstentions": sum(row["prediction"] is None for row in pairs)}
    for key in ("control_ns", "combined_ns", "added_ns", "bytes", "files"):
        values = sorted(row[key] for row in pairs)
        result[key] = {"median": median(values), "p95": values[ceil(0.95 * len(values)) - 1],
                       "max": values[-1]}
    return result
