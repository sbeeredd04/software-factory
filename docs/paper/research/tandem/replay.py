"""Recount saved local decisions, then exercise the archived products offline."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def recount(record):
    arm = record["arm"]
    app, version = arm.split("-")
    first, second = "LR" if app == "hall" else "RL"
    revised = version == "new"
    assert record["proven"] and (record["original"], record["planted"]) == ("pass", "fail")
    assert record["command"] == "python3 -B -m unittest -q contract"
    lanes = record["verified"]
    assert set(lanes) == set("LRS") and all(v["rule"] == "pass" for v in lanes.values())
    steps = ["first", "second"] + (["sibling", "repair"] if revised else [])
    expected = [first, first, first + "S", "LRS"] if revised else [first, "LR"]
    tip = record["base"]
    for step, included, row in zip(steps, expected, record["landings"], strict=True):
        blocked = revised and step == "second"
        assert row["step"] == step and row["before"] == tip and row["exit"] == 0
        assert row["rule"] == (("fail" if blocked else "pass") if revised else None)
        assert row["landed"] == (not blocked) and row["receipts"] == int(not blocked)
        assert row["reachable"] == included and row["attempts"] == int(blocked or step == "repair")
        if step == "repair":
            assert row["lane"] != lanes[second]["head"]
        else:
            lane = {"first": first, "second": second, "sibling": "S"}[step]
            assert row["lane"] == lanes[lane]["head"]
        if blocked:
            assert not row["parents"] and row["after"] == tip and row["phase"] == "build"
        else:
            assert row["parents"] == [tip, row["lane"]] and row["after"] != tip and row["phase"] == "done"
        tip = row["after"]
    grades = {"control": 0}
    if revised:
        grades.update(safe=0, recovered=0)
    else:
        grades["combined"] = 20 if app == "hall" else 14
    assert record["grades"] == {
        name: {"checks": 80, "errors": errors, "guard_exit": int(bool(errors))}
        for name, errors in grades.items()
    }
    print(arm, "saved correct outputs", {key: 80 - value for key, value in grades.items()}, flush=True)


if __name__ == "__main__":
    if not __debug__ or sys.version_info < (3, 11):
        raise SystemExit("Use Python 3.11 or later with assertions enabled.")
    saved = json.loads((ROOT / "landings.json").read_text(encoding="utf-8"))
    assert saved["schema"] == 1
    assert [row["arm"] for row in saved["records"]] == ["hall-old", "hall-new", "yard-old", "yard-new"]
    for row in saved["records"]:
        recount(row)
    subprocess.run([sys.executable, "-IB", ROOT / "product.py"], check=True)
