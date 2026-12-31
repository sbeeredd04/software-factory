"""Recount the two recorded verification studies. No subprocesses or project writes."""
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).parent


def rows(name, version):
    data = [json.loads(line) for line in (ROOT / name).read_text().splitlines()]
    return [row for row in data if row["version"] == version]


def pair(case):
    """Only the same nominated test and credited arguments on both products can earn proof."""
    for args in case["credited"]:
        runs = [c for c in case["calls"] if c["witness"] and c["args"] == args]
        red = any(c["value"] == 7 and c["exit"] == 1 and c["assertion"] for c in runs)
        green = any(c["value"] == 11 and c["exit"] == 0 for c in runs)
        if red and green:
            return True
    return False


def holdout(version):
    data = rows("holdout.jsonl", version)
    assert len({r["case"] for r in data}) == len(data) == 26
    assert Counter(r["group"] for r in data) == dict(
        standard=3, direct=5, explicit_pytest=3, negative=10, boundary=1, repair=1, exploratory=3)
    main = [r for r in data if r["group"] not in ("repair", "exploratory")]
    verified = [r for r in main if r["group"] != "boundary"]
    effects = {}
    for r in data:
        if r["group"] == "boundary":
            assert r["config_exit"] == 1 and r["refusal"] == "masked_exit" and "calls" not in r
            continue
        assert r["verify_exit"] == 0 and r["persisted"] and r["side_effects_accounted_for"]
        accepted = r["group"] == "standard"
        assert pair(r) == accepted == bool(r["credited"])
        assert (r["verdict"], r["phase"]) == (("pass", "integrate") if accepted else ("fail", "build"))
        if r["group"] == "explicit_pytest":
            assert r["calls"] == []
        if r["group"] == "direct":
            assert r["advice"] == (version == "candidate")
        assert r["advice"] == r["brief_changed"]
        effects[r["case"]] = (r["calls"], r["credited"], r["verdict"], r["phase"])
    calls = sum(len(r["calls"]) for r in verified)
    unique = sum(len({(tuple(c["args"]), c["value"]) for c in r["calls"]}) for r in verified)
    assert (calls, calls - unique) == (27, 1)
    assert sum(r.get("advice", False) for r in data) == (10 if version == "candidate" else 0)
    print(version, "holdout: 3/11 proofs, 0/10 false acceptances, 1 config refusal, 27 calls, 1 repeat")
    print("Primary setup and verification seconds:", round(sum(r["setup_ms"] for r in main) / 1000, 3),
          round(sum(r["verify_ms"] for r in verified) / 1000, 3))
    return effects


def playback(version):
    data = rows("playback.jsonl", version)
    fresh, = [r for r in data if r["stage"] == "intake"]
    assert (fresh["late"], fresh["tautology"]) == ("illegal_transition", "unusable_example")
    assert fresh["baseline_assertion"] and fresh["locks"] == [True, True] and fresh["released"] == 2
    assert (fresh["verdict"], fresh["phase"], fresh["example"]) == ("pass", "integrate", "base exit 1; change exit 0")
    assert fresh["project_check"] == "python3 -B check_stamp.py"
    attempts = [r for r in data if r["stage"] != "intake"]
    assert Counter(r["stage"] for r in attempts) == dict(empty=2, broken=3, fixed=3)
    contents, effects = {}, {}
    for r in attempts:
        stage = r["stage"]
        assert r["restored"] and r["exit"] == 0 and r["checks"]["test"] == "pass"
        assert contents.setdefault(stage, r["files"]) == r["files"]
        assert (r["checks"]["feature player"] == "fail") == (stage == "broken")
        assert (r["checks"].get("change-test") == "pass") == (r["arm"] == "test_stamp.py-change")
        if stage == "broken":
            assert {"reader 0:00 1:87", "reader -1:59 3:07"} <= set(r["calls"])
        expected = stage == "fixed" and r["arm"] == "test_stamp.py-change"
        assert (r["verdict"], r["phase"]) == (("pass", "integrate") if expected else ("fail", "build"))
        if expected:
            assert r["checks"]["change-test"] == "pass" and {"real -1:59 3:07", "real 0:00 3:07"} <= set(r["calls"])
        assert r["repeats"] == len(r["calls"]) - len(set(r["calls"]))
        effects[stage, r["arm"]] = r["checks"], r["calls"], r["files"]
    assert len(effects) == 8 and sum(len(r["calls"]) for r in attempts) == 26
    assert sum(r["repeats"] for r in attempts) == 3
    assert sum(r["advice"] for r in attempts) == (3 if version == "candidate" else 0)
    print(version, "playback: 1/8 integrated, 3 regressions caught, 26 observations, 3 repeats, fresh proof passed")
    return effects


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Replay needs assertions enabled")
    for study in (holdout, playback):
        assert study("baseline") == study("candidate")
