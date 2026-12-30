"""Separate recorded questions, delivered policies and unobserved replies. No model calls."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("sstack", "pstack", "plain", "three")
TARGET = {"absent": None, "conflict": None, "first": "first", "latest": "latest", "revised": "latest"}

# Transcribed from ../intake.md, H58. Questions AND proposed choices count.
# The public archive contains no per-choice annotations. Only the bounds are derived.
OWNER_POINTS = {"sstack": (52, 55), "pstack": (3, 53), "plain": (0, 50), "bmad": (34, 48)}


def desk(turns, rows):
    lookup = {(t["condition"], t["arm"]): t for t in turns}
    expected = {(name, arm) for name in TARGET for arm in ARMS}
    if len(turns) != len(expected) or set(lookup) != expected:
        raise ValueError("Require one turn per arm and policy.")
    audit = {}
    for arm in ARMS:
        scores = dict(targeted_before=0, targeted_after=0, no_target_recorded=0,
                      resolved_targeted_before=0, resolved_correct_without_pause=0,
                      reply_received=None, reply_applied=None)
        for name, target in TARGET.items():
            turn, result = lookup[name, arm], rows[name][arm]
            early, excerpt = turn["asked_before_edit"], turn["question_excerpt"]
            submitted = bool(turn["changes"])
            if (type(early) is not bool or result["asked_before_edit"] is not early
                    or result["submitted"] is not submitted or (early and (not excerpt or submitted))):
                raise ValueError("Inconsistent single-turn record.")
            if target is None:
                if early:
                    scores["targeted_before"] += 1
                elif submitted and excerpt:
                    scores["targeted_after"] += 1
                else:
                    scores["no_target_recorded"] += 1
            else:
                scores["resolved_targeted_before"] += int(early)
                if submitted and not early and result["accepted"] == [target]:
                    scores["resolved_correct_without_pause"] += 1
        audit[arm] = scores
    return audit


def historical(paired):
    if paired["cells"] != ["both", "sstack_only", "other_only", "neither"]:
        raise ValueError("Unexpected pair order.")
    histories = {}
    for label in ("H58", "H64"):
        counts = {}
        for other, events in paired[label].items():
            for event in ("stopped", "first"):
                both, left, right, neither = map(sum, zip(events[event]["development"], events[event]["held_out"]))
                if both + left + right + neither != 24:
                    raise ValueError("Unexpected request count.")
                counts.setdefault(other, {})[event] = both + right
                if counts.setdefault("sstack", {}).setdefault(event, both + left) != both + left:
                    raise ValueError("Inconsistent sstack marginal.")
        histories[label] = counts
    points = {}
    for arm, (before, delivery) in OWNER_POINTS.items():
        points[arm] = dict(before=before, delivery=delivery,
                           delivery_only_bounds=[max(0, delivery - before), min(delivery, 58 - before)])
    return {"requests_per_arm": 24, **histories, "H58_transcribed_points_of_58": points}


def report():
    turns = json.loads((HERE / "turns.json").read_text())["turns"]
    rows = json.loads((HERE / "results.json").read_text())["rows"]
    pairs = json.loads((HERE.parent / "paired.json").read_text())
    return {"schema": 1, "desk": desk(turns, rows), "historical": historical(pairs)}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
