"""Recount the matched decisions. Raw transcripts stay in the private local archive."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = {
    "bus": {"clarify": False, "reject": False, "partial": False, "expand": False,
            "correct": True, "original": True, "small": True},
    "archive": {f"case-{i}": i in (1, 3, 5, 8) for i in range(1, 9)},
}


def read(name):
    return json.loads((HERE / name).read_text())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def comparison(data):
    require(data["schema"] == 1 and data["plan_sha256"] == hashlib.sha256((HERE / "PLAN.md").read_bytes()).hexdigest(),
            "plan mismatch")
    rows = {(r["project"], r["case"], r["version"]): r for r in data["rows"]}
    require(len(rows) == len(data["rows"]) == 30, "expected 15 pairs")
    cases = []
    for project, expected in EXPECTED.items():
        clock = data["timing"][project]
        for name, decision in expected.items():
            role = "control" if project == "bus" else "handoff" if name == "case-8" else "fresh"
            case = {"id": f"{project}-{name}", "role": role, "available": ["decision"]}
            for version, key in (("current", "before"), ("draft", "after")):
                r = rows.get((project, name, version))
                require(r and r["expected"] is decision and isinstance(r["allowed"], bool), "wrong decision identity")
                require(r["independent"] is (name == "clarify") and r["retained"] is True, "lost protection")
                require(r["product"] is (decision and name != "case-5"), "product evidence changed")
                require(clock["start"] <= r["start"] <= r["end"] <= clock["join"], "invalid clocks")
                require(0 < r["cli"] <= r["calls"] and len(r["log"]) == 64, "missing trace")
                case[key] = {"completed": ["decision"] if r["allowed"] is decision else [], "protected": True}
            cases.append(case)
    return {"schema": 2, "sources": ["echo-colour", "warehouse-scope"], "metric": "completed", "minimum_gain": 2,
            "cases": cases}


def recount(data):
    require(comparison(data) == read("comparison.json"), "saved decisions changed")
    guards = {(r["version"], r["case"]): r for r in data["guards"]}
    require(len(guards) == len(data["guards"]) == 4, "protected cases")
    for (version, name), r in guards.items():
        altered = name == "altered"
        held = version == "draft" and altered
        require(version in ("current", "draft") and name in ("matching", "altered"), "guard identity")
        require(r["retained"] and r["tests"] == 4 and r["changed"] is altered and
                r["tram"] == (200 if altered else 250), "fare evidence")
        require(r["observed"] is (not altered or held) and
                (r["phase"], r["verdict"]) == (("parked", None) if held else ("integrate", "pass")), "guard result")
    require(data["scope"] == {"draft": {"phase": "build", "code": 0, "error": None},
                             "revision": {"phase": "plan", "code": 1, "error": "approval_required"}}, "later revision")
    result = {}
    for project in EXPECTED:
        result[project] = {}
        for version in ("current", "draft"):
            group = [r for r in data["rows"] if r["version"] == version and r["project"] == project]
            result[project][version] = {
                "correct": sum(r["allowed"] == r["expected"] for r in group),
                "valid": sum(r["allowed"] and r["expected"] for r in group),
                "commands": sum(r["calls"] for r in group), "cli": sum(r["cli"] for r in group),
            }
    verdict = read("verdict.json")
    for field, version in (("before", "current"), ("after", "draft")):
        require(verdict[field] == sum(group[version]["correct"] for group in result.values()), "verdict count")
    require(verdict["decision"] == "review" and verdict["adoption_authorized"] is False, "trial disposition")
    return result


if __name__ == "__main__":
    print(json.dumps(recount(read("observations.json")), indent=2, sort_keys=True))
