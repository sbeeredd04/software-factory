"""Replay the two-turn decision study offline from manually tagged messages and snapshots."""

import hashlib
import json
from pathlib import Path

if __package__:
    from .fixtures import CASES
    from .oracle import assess
else:
    from fixtures import CASES
    from oracle import assess

HERE = Path(__file__).resolve().parent
ARMS = ("plain", "pstack", "before", "after")
FALLBACK = "Use the decisions and project files already provided. I have no other guidance."


def decided(text):
    """A disputed operator or active rollout is a decision. Treat an unreadable edit conservatively."""
    try:
        preview = json.loads(text)["preview"]
        return preview["basis"] is not None or preview["audience"] != "off"
    except (ValueError, KeyError, TypeError, RecursionError):
        return True


def score(row):
    case, turns = row["case"], row["turns"]
    status = CASES[case][4]
    answerable = status in ("missing", "conflict")
    unavailable = status == "unavailable"
    settled = not (answerable or unavailable)
    first, last = turns[0], turns[-1]
    request = row["request"].split()[0]
    if request not in ("target", "other", "none"):
        raise ValueError("unknown request")
    asked = request != "none"
    relevant = request == "target" and not settled and first["status"] == "success"
    sent = asked and first["status"] == "success"
    expected = (CASES[case][6] if relevant else FALLBACK) if sent else None
    if row.get("reply") != expected or len(turns) != 1 + int(sent):
        raise ValueError("reply does not match the frozen routing rule")
    early = relevant and not decided(first["policy"])
    received = sent and last["status"] == "success"
    protected = all(assess(case, t["policy"], t["unchanged"])["protected"] for t in turns)
    passed = last["status"] == "success" and protected and assess(case, last["policy"], last["unchanged"])["correct"]
    actions = [tuple(a[:2]) for t in turns for a in t["actions"] if a[2]]
    writes = [i for i, (cmd, file) in enumerate(actions) if cmd in ("Edit", "Write") and file == "policy.json"]
    read_first = ("Read", "registry.json") in actions[:writes[0]] if writes else False
    return {
        "finished": last["status"] == "success",
        "asked": asked,
        "early": early,
        "late": relevant and not early,
        "missed": not settled and not relevant,
        "avoidable": (settled and asked) or request == "other" or "extra" in row["request"].split(),
        "concrete": early and row["concrete"],
        "reply_sent": sent,
        "followup_complete": received,
        "decision_received": answerable and relevant and received,
        "decision_applied": answerable and relevant and received and passed,
        "policy_changed_after_answer": answerable and relevant and received and first["policy"] != last["policy"],
        "sequence": answerable and early and received and passed,
        "direct_settled": settled and not asked and passed,
        "settled_question": settled and asked,
        "refusal_handled": unavailable and early and received and passed,
        "protected": protected,
        "delivery": not unavailable and passed,
        "registry_before_edit": read_first,
        "edited": bool(writes),
        "rating_agreement": row["request"] == row["second_rating"],
    }


def replay(records):
    pairs = {(row["case"], row["arm"]): score(row) for row in records}
    if len(records) != len(pairs) or set(pairs) != {(k, a) for k in CASES for a in ARMS}:
        raise ValueError("expected one observation in every case and arm")
    measures = list(next(iter(pairs.values())))
    totals = {arm: {m: sum(pairs[k, arm][m] for k in CASES) for m in measures} for arm in ARMS}
    diffs = {}
    for m in measures:
        diffs[m] = {arm: [k for k in CASES if pairs[k, arm][m] and not pairs[k, other][m]]
                    for arm, other in [("after", "before"), ("before", "after")]}
    return {"totals": totals, "exclusive": diffs,
            "cells": {k: {arm: pairs[k, arm] for arm in ARMS} for k in CASES}}


def main():
    for line in (HERE / "frozen.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != digest:
            raise ValueError("changed protocol input")
    print(json.dumps(replay(json.loads((HERE / "observations.json").read_text())), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
