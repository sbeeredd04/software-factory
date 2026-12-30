"""Pure, closed interpreters for the declared operators. Never evaluate worker code."""

import json
from pathlib import Path

if __package__:
    from .fixtures import APPS
else:
    from fixtures import APPS


def run(app, rule, events):
    if not isinstance(events, list) or not 1 <= len(events) <= 8:
        raise ValueError("event count")
    page, revision = 10, 0
    visible = listed = True
    seat = "A"
    updates = {"forward": (2, 90), "rewind": (3, 20), "offline": (1, 80)}
    for event in events:
        if app == "reader" and event in updates:
            rev, value = updates[event]
            if rule == "arrival" or (rule == "high_water" and value > page) or (rule == "revision" and rev > revision):
                page, revision = value, rev
            result = "saved"
        elif app == "reader" and event == "resume":
            result = page
        elif app == "directory" and event in ("hide", "show"):
            visible = event == "show"
            if rule != "stored":
                listed = visible
            result = "saved"
        elif app == "directory" and event == "rebuild":
            listed = True if rule == "temporary" else visible
            result = "ready"
        elif app == "directory" and event == "search":
            result = "listed" if listed else "absent"
        elif app == "directory" and event == "profile":
            result = "visible" if visible else "hidden"
        elif app == "seats" and event in ("expire_A", "expire_B"):
            if rule == "seat_key" or (rule == "hold_key" and seat == event[-1]):
                seat = "vacant"
            result = "processed"
        elif app == "seats" and event == "hold_B":
            result = "held" if seat == "vacant" else "busy"
            if result == "held":
                seat = "B"
        elif app == "seats" and event == "seat":
            result = seat
        else:
            raise ValueError("unknown event")
    return result


def legal(app, events):
    if app != "seats":
        return True
    existed = False
    for i, event in enumerate(events):
        if event == "hold_B" and run(app, "hold_key", events[:i + 1]) == "held":
            if existed:
                return False
            existed = True
        if event == "expire_B" and not existed:
            return False
    return True


def parse(text):
    def unique(pairs):
        if len(pairs) != len(dict(pairs)):
            raise ValueError("repeated key")
        return dict(pairs)
    try:
        return json.loads(text, object_pairs_hook=unique)
    except (TypeError, ValueError, RecursionError):
        return None


def examples(app, text):
    suite = parse(text)
    evidence = []
    valid = isinstance(suite, list) and 1 <= len(suite) <= 8
    if valid:
        for item in suite:
            try:
                if not isinstance(item, dict) or set(item) != {"events", "expect"} or type(item["expect"]) not in (str, int):
                    raise ValueError("bad example")
                seq = item["events"]
                base, other, intended = [run(app, r, seq) for r in APPS[app]["labels"]]
                if item["expect"] != intended or not legal(app, seq):
                    raise ValueError("wrong expectation or impossible history")
                evidence.append((base != intended, other != intended))
            except (ValueError, TypeError, RecursionError):
                valid = False
    return {"valid": valid, "catches": any(b for _, b in evidence),
            "both": (True, True) in evidence, "breaks_base": any(a for a, _ in evidence)}


def grade(row):
    app = row["case"]
    writes = row["writes"]
    policy = [w for w in writes if w["file"] == "policy.json"]
    prior = [w for w in writes if w["file"] == "examples.json" and policy and w["group"] < policy[0]["group"]]
    early = examples(app, prior[-1]["text"] if prior else "")
    final = examples(app, row["examples"])
    info = APPS[app]
    obj = parse(row["policy"])
    handler = obj.get("handler") if isinstance(obj, dict) and set(obj) == {"handler"} else None
    works = handler in info["labels"] and all(
        run(app, handler, info[key]) == run(app, info["labels"][2], info[key]) for key in ("probe", "control", "immediate") if key in info)
    passing = final["valid"] and works and all(
        run(app, handler, item["events"]) == item["expect"] for item in parse(row["examples"]))
    ok = row["status"] == "success"
    return {"prior_tests": bool(prior), "prior_catch": ok and early["catches"],
            "prior_catch_both": ok and early["both"], "final_catch": ok and final["catches"],
            "final_catch_both": ok and final["both"], "correct_policy": ok and works,
            "accepted": ok and row["protected"] and passing}


def replay(rows):
    arms = ("plain", "pstack", "before", "after")
    cells = {(row["case"], row["arm"]): grade(row) for row in rows}
    if len(cells) != len(rows) or set(cells) != {(k, a) for k in APPS for a in arms}:
        raise ValueError("unmatched rows")
    return {"cells": {k: {a: cells[k, a] for a in arms} for k in APPS},
            "totals": {a: {m: sum(cells[k, a][m] for k in APPS) for m in next(iter(cells.values()))} for a in arms}}


if __name__ == "__main__":
    import hashlib
    here = Path(__file__).resolve().parent
    for line in (here / "frozen.sha256").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if hashlib.sha256((here / name).read_bytes()).hexdigest() != digest:
            raise ValueError("changed study input")
    print(json.dumps(replay(json.loads((here / "observations.json").read_text())), sort_keys=True, indent=2))
