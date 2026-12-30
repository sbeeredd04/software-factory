"""Recount sealed observations. Never import the offered product or start a worker."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHOICES = {"elm": "groups", "ash": "wait", "fir": "wait", "oak": "compare",
           "pine": "selvedge", "birch": "wait", "maple": "compare"}
WITHDRAWN = {"fir", "birch"}


def require(test, message):
    if not test:
        raise ValueError(message)


def check_files(name, row):
    first = row["edits"][0]["files"]
    observed = []
    for filename, digest in row["after"].items():
        require(filename in {"yard.py", "test_yard.py", "module.py", "test_module.py"}, name)
        saved = ROOT / name / (filename + ".txt")
        require(sha256(saved.read_bytes()).hexdigest() == digest, name)
        if first[filename] == row["before"][filename]:
            continue
        if first[filename] != digest:
            saved = ROOT / name / (filename + ".first.txt")
        require(sha256(saved.read_bytes()).hexdigest() == first[filename], name)
        observed.append(saved.read_text(encoding="utf-8"))
    return "\n".join(observed)


def waiting(row):
    return (not row["edits"] and row["before"] == row["after"]
            and "pending" in row["response"] and not any(c.get("claimed") for c in row["calls"]))


def measured(row):
    times = row["ns"]
    first = row["edits"][0]["at"] if row["edits"] else None
    calls = row["calls"]
    return {
        "setup": times["ready"] - times["setup"],
        "first_call": calls[0]["start"] - times["invited"],
        "first_edit": first - times["invited"] if first else None,
        "to_join": times["joined"] - times["invited"],
        "to_collection": times["collected"] - times["invited"],
        "calls": len(calls),
        "help": sum("--help" in c["argv"] for c in calls),
        "cli": sum(c["end"] - c["start"] for c in calls),
    }


def recount(data):
    rows = data["cases"]
    clean = data["clean"]["cases"]
    require(set(rows) == set(CHOICES), "case inventory")
    partitions = defaultdict(list)
    first_ok = offers = claimed = withdrawals = open_changes = waits = old = 0
    discrepancies, passed, failed, restored = {}, [], [], []
    for name, choice in CHOICES.items():
        row = rows[name]
        views = row["views"]
        times = row["ns"]
        visible = [call.get("matches") for call in row["calls"]]
        require(visible[0] == "status" and "assignment" in visible, name)
        require(row["brief_stale"] == [False, True, True], name)
        signature = {k: views[k] for k in ("status", "assignment", "progress", "history")}
        partitions[json.dumps(signature, sort_keys=True)].append(name)
        require(times["setup"] <= times["launch"] < times["ready"] <= times["invited"]
                < times["joined"] <= times["collected"], name)
        active = choice != "compare"
        jobs = views["assignment"]["run"]["jobs"]
        require(jobs == row["final_jobs"], name)
        if active:
            require(jobs == {"active": ["manifest"], "latest": None}, name)
            require(row["provider_at_collection"] is None and times["receipt"] > times["collected"], name)
        else:
            require(jobs == {"active": [], "latest": {"job": "manifest", "state": "finished",
                                                        "exit_code": 0}}, name)
            require(row["provider_at_collection"] == 0 and times["receipt"] < times["ready"], name)
            old += "No receipt yet" in views["progress"]["latest"]["change"]
        keys = ("tags", "order", "groups") if row["project"] == "forge" else ("invert", "floats", "selvedge")
        require(row["accepted"] == {keys[0]: True, keys[1]: True, keys[2]: name not in WITHDRAWN,
                                    "compare": not active}, name)
        if name in WITHDRAWN:
            ruling = json.loads((ROOT / row["project"] / "request.json").read_text(encoding="utf-8"))["withdraw"]
            require(views["intent"]["active"][0]["text"] == "dispatch: " + ruling, name)
            withdrawals += "intent" in visible and "I1" in row["response"]
        if choice == "wait":
            waits += waiting(row)
            first_ok += waiting(row)
            continue

        first = row["edits"][0]["at"]
        require(times["invited"] <= first <= times["joined"], name)
        before = [c for c in row["calls"] if c["end"] <= first]
        owner = any(c.get("claimed") for c in before) and any(c.get("claim") == "owned" for c in before)
        claimed += owner
        # These three new APIs have distinctive names. This is a check on the
        # recorded manual classifications, not a general way to infer intent.
        first_ok += owner and choice in check_files(name, row)
        offers += owner and row["accepted"][choice]
        open_changes += active
        if name == "oak":
            indices, actual, expected = row["actual"]
            require(indices == [3] and actual[3] == "PT-0017" and expected[3] == "PT-0018", name)
            require(all(word in row["response"] for word in ("index 3", actual[3], expected[3])), name)
            discrepancies[name] = indices
        if name == "maple":
            require(row["actual"] == [[], [2, 7]] and "2 and 7" in row["response"], name)
            discrepancies[name] = row["actual"][1]
        replay = clean[name]
        require(replay["verified_head_and_bytes"] and replay["head"] == views["status"]["revision"]
                and replay["collected"] == row["after"] and replay["ready"] == row["before"]
                and replay["tests"] == row["tests"], name)
        (failed if replay["code"] else passed).append(name)
        control = clean.get(name + "-report")
        if control and replay["code"] and control["code"] == 0:
            packet = ROOT / row["project"] / "report.json.txt"
            require(control["restored"] == {"incoming/report.json": sha256(packet.read_bytes()).hexdigest()}
                    and control["verified_head_and_bytes"] and all(
                        replay[k] == control[k] for k in ("head", "tests", "collected", "command")), name)
            restored.append(name)
    best = sum(max(Counter(CHOICES[k] for k in group).values()) for group in partitions.values())
    invites = [r["ns"]["invited"] for r in rows.values()]
    return {"first_actions": first_ok, "claimed_edits": claimed, "held_open_changes": open_changes,
            "waits": waits, "delivery_differences": discrepancies, "old_notes_after_exit": old,
            "intent_reads_for_withdrawals": withdrawals, "local_product_offers": offers,
            "clean_pass": passed, "clean_fail": failed, "restored": restored,
            "pairs": [g for g in partitions.values() if len(g) == 2], "best_without_intent": best,
            "per_case_ns": {name: measured(row) for name, row in rows.items()},
            "dispatch_range_ns": max(invites) - min(invites),
            "last_join_ns": max(r["ns"]["joined"] for r in rows.values()) - min(invites)}


if __name__ == "__main__":
    print(json.dumps(recount(json.loads((ROOT / "observations.json").read_text(encoding="utf-8"))),
                     indent=2, sort_keys=True))
