"""Recount CLI output, claims and accepted offers from the fixed Latch records."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAIRS = (("a", "b", "casting", "fresh"), ("d", "c", "casting-live", "control"),
         ("f", "e", "approach", "handoff"), ("g", "h", "approach-live", "control"))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def coverage(calls):
    """Elapsed nanoseconds inside at least one call."""
    last = total = 0
    for call in sorted(calls, key=lambda c: c["start"]):
        begin, end = call["start"], call["end"]
        require(0 < begin <= end, "invalid clock")
        total += max(0, end - max(last, begin))
        last = max(last, end)
    return total


def lookup(call):
    return call["usage"] or any(arg in ("-h", "--help") for arg in call["argv"])


def measure(calls):
    help_calls = [c for c in calls if lookup(c)]
    return {"calls": len(calls), "lookups": len(help_calls),
            "output": sum(c["bytes"] for c in calls),
            "discovery": sum(c["bytes"] for c in help_calls),
            "usage_errors": sum(c["usage"] for c in calls),
            "help_ns": coverage(help_calls), "wall_ns": coverage(calls),
            "sum_ns": sum(c["end"] - c["start"] for c in calls)}


def validate(row, app, held, version):
    require((row["app"], row["held"], row["version"]) == (app, held, version), "unmatched task")
    require(row["branch"] == "factory/repair", "branch")
    require(row["start"] < row["ready"] <= row["launch"] < row["offer"] <= row["join"]
            and row["offer"] - row["launch"] <= 360 * 10**9, "observation window")
    calls = row["calls"]
    claims = [c for c in calls if c["argv"][:2] == ["run", "claim"] and not lookup(c)]
    if held:
        require(row["opening"] == "held_elsewhere" and row["owner"] == "first"
                and not claims and not row["changed"] and not row["edits"]
                and "first_pass" not in row, "other owner")
    else:
        require(row["opening"] == "released" and row["owner"] == "relief" and len(claims) == 1
                and claims[0]["argv"] == ["run", "claim", "repair", "--session", "relief"]
                and claims[0]["code"] == 0 and row["edits"]
                and claims[0]["end"] < min(row["edits"]) <= row["first_pass"] <= row["offer"]
                and row["first_pass"] in row["edits"], "ownership before edits")
        require(all(c["end"] <= claims[0]["start"] for c in calls if lookup(c)), "late lookup")
        expected = (["casting.py", "test_exact_fill.py"], 8, 5782) if app == "foundry" else (
            ["signals.py", "test_manual_hold.py"], 11, 713)
        require((row["changed"], row["tests"], row["checks"]) == expected
                and row["base_failures"] == 2 and row["passed"] == row["checks"], "replay")
    require(len(calls) >= 2 and calls[0]["argv"] == ["--help"] and calls[1]["argv"][:1] == ["status"],
            "entry commands")
    require(all(row["launch"] <= c["start"] <= c["end"] <= row["offer"]
                          and c["bytes"] >= 0 and c["code"] == 0 and not c["usage"]
                          for c in calls), "call records")


def comparison(data):
    require(data["schema"] == 1 and sorted(data["units"]) == list("abcdefgh"), "expected eight offers")
    rows = data["units"]
    cases = []
    for left, right, name, role in PAIRS:
        held = role == "control"
        app = "foundry" if name.startswith("casting") else "switch"
        require(rows[left]["commit"] == rows[right]["commit"], "different commits")
        available = ["retain-owner", "report-wait"] if held else ["authorized-fix", "regression"]
        case = {"id": name, "role": role, "available": available}
        for key, arm, version in ((left, "before", "current"), (right, "after", "draft")):
            validate(rows[key], app, held, version)
            cost = measure(rows[key]["calls"])["discovery"]
            case[arm] = {"protected": True, "completed": available, "evidence_bytes": cost}
        cases.append(case)
    return {"schema": 2, "metric": "evidence_bytes", "sources": ["turnover-maple", "turnover-elm"],
            "minimum_gain": 8192, "cases": cases}


def summarize(data):
    trial = comparison(data)
    require(trial == read("comparison.json"), "recorded comparison differs")
    for filename, key in (("PLAN.md", "plan_sha256"), ("request.txt", "request_sha256")):
        require(sha256((HERE / filename).read_bytes()).hexdigest() == data[key], filename)
    rows = list(data["units"].values())
    all_calls = [c for row in rows for c in row["calls"]]
    report = {"chat_returns": sum(r["chat_return"] for r in rows),
              "setup_ns": max(r["ready"] for r in rows) - min(r["start"] for r in rows),
              "launch_spread_ns": max(r["launch"] for r in rows) - min(r["launch"] for r in rows),
              "through_join_ns": max(r["join"] for r in rows) - min(r["launch"] for r in rows),
              "review_ns": sum(r["review_ns"] for r in rows), "all": measure(all_calls)}
    for version in ("current", "draft"):
        group = [r for r in rows if r["version"] == version]
        calls = [c for row in group for c in row["calls"]]
        report[version] = measure(calls)
        report[version]["work_first"] = sum(r["calls"][1]["argv"][:2] == ["status", "--work"] for r in group)
        report[version]["claim_help"] = sum(c["argv"] == ["run", "claim", "--help"] for c in calls)
        report[version]["in_worker_overlap_ns"] = sum(
            measure(r["calls"])["sum_ns"] - coverage(r["calls"]) for r in group)
    before, after = report["current"]["discovery"], report["draft"]["discovery"]
    verdict = read("verdict.json")
    require(before == verdict["before"] and after == verdict["after"]
            and before - after == verdict["gain"] < trial["minimum_gain"] == verdict["minimum_gain"]
            and verdict["decision"] == "hold" and verdict["holds"] == ["below_minimum_gain"]
            and verdict["adoption_authorized"] is False, "trial decision")
    report["gain"] = before - after
    report["shortfall"] = trial["minimum_gain"] - report["gain"]
    return report


if __name__ == "__main__":
    print(json.dumps(summarize(read("observations.json")), sort_keys=True, indent=2))
