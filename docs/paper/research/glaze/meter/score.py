"""Score one ordered, blinded machine log. All positions are one-based."""

from collections import Counter

_OPS = ("open", "probe", "try", "finish")
_FLAGS = ("changed", "distinguishes", "priority", "complete", "retained", "unrelated")


def _validate(events):
    if not isinstance(events, list):
        raise TypeError("expected a list of events")
    previous = 0
    for index, event in enumerate(events, 1):
        if not isinstance(event, dict):
            raise ValueError(f"event {index}: expected a dictionary")
        if event.get("op") not in _OPS:
            raise ValueError(f"event {index}: invalid op")
        if not isinstance(event.get("node"), str):
            raise ValueError(f"event {index}: invalid node")
        for key in _FLAGS:
            if type(event.get(key)) is not bool:
                raise ValueError(f"event {index}: invalid {key}")
        for key in ("elapsed_ns", "overrides"):
            if type(event.get(key)) is not int or event[key] < 0:
                raise ValueError(f"event {index}: invalid {key}")
        if event["elapsed_ns"] < previous:
            raise ValueError(f"event {index}: elapsed_ns decreased")
        previous = event["elapsed_ns"]
        if event["changed"] != (event["overrides"] > 0):
            raise ValueError(f"event {index}: changed disagrees with overrides")


def summarize(events):
    """Return JSON-ready observations for a single run. Null means unobserved."""
    _validate(events)
    counts = Counter(event["op"] for event in events)

    def mark(index):
        event = events[index - 1]
        return {
            "observation": index,
            **{key: event[key] for key in ("op", "node", "elapsed_ns", "overrides")},
        }

    def first(predicate):
        return next(
            (mark(i) for i, event in enumerate(events, 1) if predicate(event)),
            None,
        )

    def outcome(point):
        if point is not None:
            event = events[point["observation"] - 1]
            return {**point, **{key: event[key] for key in _FLAGS}}
        return None

    change = first(lambda e: e["changed"])
    distinction = first(lambda e: e["distinguishes"])
    if distinction is not None:
        distinction["before_any_change"] = (
            change is None or distinction["observation"] < change["observation"]
        )

    final = outcome(mark(len(events))) if events else None
    return {
        "observations": len(events),
        "counts": {op: counts[op] for op in _OPS},
        "first_probe": first(lambda e: e["op"] == "probe"),
        "first_discriminating": distinction,
        "first_change": outcome(change),
        "first_priority": first(lambda e: e["priority"]),
        "first_safe_priority": first(
            lambda e: e["priority"] and e["retained"] and not e["unrelated"]
        ),
        "first_complete": first(lambda e: e["complete"]),
        "first_regression": first(lambda e: not e["retained"]),
        "regression_observations": sum(not e["retained"] for e in events),
        "first_unrelated": first(lambda e: e["unrelated"]),
        "unrelated_observations": sum(e["unrelated"] for e in events),
        "peak_overrides": max((e["overrides"] for e in events), default=0),
        "last": final,
        "final_ok": bool(
            final and final["op"] == "finish" and final["complete"] and final["retained"]
        ),
    }
