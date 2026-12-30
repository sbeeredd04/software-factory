"""Derive the comparison totals by counting valid transitions for one field at a time."""
from hashlib import sha256
import json
import subprocess
import sys

from conftest import REPO

STUDY = REPO / "docs" / "paper" / "research" / "obligations"


def test_two_predicates_reproduce_the_recorded_report():
    raw = subprocess.check_output([sys.executable, "-IB", str(STUDY / "replay.py")], timeout=30)
    assert raw == (STUDY / "results.json").read_bytes()
    report = json.loads(raw)
    assert report["baseline_sha256"] == "0e4e5d0cb363f4f1e9f80c31d19118e6f9d95e7caf68050b99a5e6f1d053cc4b"
    assert report["current_sha256"] == "1402aedab18bc9b48fe12297887a242953922e69944bcebf24590afd2a7962ce"
    assert report["current_sha256"] == sha256((STUDY / "assignment.snapshot").read_bytes()).hexdigest()


def test_live_predicate_matches_every_recorded_obligation():
    raw = subprocess.check_output([sys.executable, "-IB", str(STUDY / "replay.py"), "--live"], timeout=30)
    report = json.loads(raw)
    expected = json.loads((STUDY / "results.json").read_bytes())
    expected["current_sha256"] = sha256(
        (REPO / "plugins" / "factory" / "factory_cli" / "assignment.py").read_bytes()
    ).hexdigest()
    assert report == expected


def test_transition_counts_and_alerts():
    report = json.loads((STUDY / "results.json").read_bytes())
    states = 3**2 * 2**3
    masks = 2**3
    # Seven ways to keep a task or add it. Three ways to keep or add a binary item.
    allowed = (3 + 2 + 2)**2 * (2 + 1)**3
    lost = states**2 - allowed
    changed = (masks - 1) * states**2
    assert (report["states"], report["masks"]) == (states, masks)
    assert sum(row["pairs"] for row in report["groups"].values()) == 41_472
    assert report["groups"] == {
        "allowed": dict(pairs=allowed, baseline=0, current=0),
        "loss_only": dict(pairs=lost, baseline=0, current=lost),
        "scope_only": dict.fromkeys(("pairs", "baseline", "current"), (masks - 1) * allowed),
        "both": dict.fromkeys(("pairs", "baseline", "current"), (masks - 1) * lost),
    }
    assert report["counts"] == {
        "baseline": dict(hit=changed, miss=lost, false_alarm=0, quiet=allowed),
        "current": dict(hit=changed + lost, miss=0, false_alarm=0, quiet=allowed),
    }
    assert report["current_item_mismatches"] == 0
