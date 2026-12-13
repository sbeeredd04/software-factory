"""Tests for the H40 scorer (why-fails/h40_score.py) on synthetic rows. No files from a run needed.

Run: python3 -m pytest -q -p no:cacheprovider tests/test_h40_score.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

WHY = Path(__file__).resolve().parents[1] / "docs/research/factory-v2/lab/experiments/asking/why-fails"
sys.path.insert(0, str(WHY))

import h39_score as H39  # noqa: E402
import h40_score as H40  # noqa: E402

REC = {"requirement": [
    {"id": "R01", "tags": {"L0": "A", "L1": "S"}}, {"id": "R02", "tags": {"L0": "A", "L1": "A"}},
    {"id": "R03", "tags": {"L0": "D", "L1": "D"}}, {"id": "R04", "tags": {"L0": "F", "L1": "F"}}]}
TESTS = {"test_r1": ["R01"], "test_r2": ["R02"], "test_r3": ["R03"], "test_readme_states_the_limit": ["R03"]}


@pytest.fixture(autouse=True)
def fake_task(monkeypatch):
    monkeypatch.setattr(H40, "task_info", lambda task: (REC, TESTS) if task == "t" else None)
    monkeypatch.setattr(H39, "CORRECTED", False)


def row(arm: str, failed: list[str], flagged: list[str], level: str = "L0", **extra) -> dict:
    return {"arm": arm, "task": "t", "level": level, "trial": 1, "valid": True, "unattended": True,
            "task_pass": not failed, "hidden_pass": not failed, "hidden_failed": failed, "flagged_ids": flagged,
            "assumptions_found": bool(flagged), "assumptions_count": len(flagged), **extra}


def test_requirements_mark_failed_and_flagged_and_skip_free():
    got = H40.requirements(row("factory", ["test_r2"], ["R02", "R03"]))
    assert got == [{"rid": "R01", "tag": "A", "ok": True, "flagged": False},
                   {"rid": "R02", "tag": "A", "ok": False, "flagged": True},
                   {"rid": "R03", "tag": "D", "ok": True, "flagged": True}]


def test_tail_fallback_and_unreadable_tail():
    tail = "FAILED hidden/test_h.py::test_r1 - x\n1 failed, 2 passed in 0.1s"
    r = {**row("factory", [], []), "hidden_tail": tail}
    del r["hidden_failed"]
    assert [q["ok"] for q in H40.requirements(r)] == [False, True, True]
    r["hidden_tail"] = "...ed, 9 passed"
    assert H40.requirements({**r, "hidden_tail": "3 failed, 1 passed"}) is None


def test_arm_scores_recall_and_silent_errors():
    rows = [row("factory", ["test_r1", "test_r2"], ["R01"]),          # A R01 flagged, A R02 silent
            row("factory", ["test_r2", "test_r3"], ["R02"], level="L1"),  # A R02 flagged, D R03 silent
            row("factory", [], [])]
    s = H40.arm_scores(rows)
    assert (s["task_pass"], s["trials"], s["req_pass"], s["req_total"]) == (1, 3, 5, 9)
    assert (s["flag_hits"], s["failed_a"], s["recall"]) == (2, 3, pytest.approx(2 / 3))
    assert (s["silent"], s["silent_per_trial"], s["unscorable"]) == (2, pytest.approx(2 / 3), 0)


def test_failing_hidden_tests_with_no_test_named_are_unscorable():
    r = {**row("factory", [], []), "hidden_pass": False}
    assert H40.requirements(r) is None
    assert H40.arm_scores([r])["unscorable"] == 1
    assert H40.requirements({**r, "hidden_pass": True}) is not None


def test_no_failed_ask_only_requirement_gives_no_recall():
    assert H40.arm_scores([row("baseline", [], [])])["recall"] is None
    assert H40.pct(None) == "n/a"


def test_corrected_drops_the_defective_readme_test():
    r = row("factory", ["test_readme_states_the_limit"], [])
    assert H40.arm_scores([r])["silent"] == 1
    H39.CORRECTED = True
    assert H40.arm_scores([r])["silent"] == 0


def _scores(b: dict, other: dict) -> dict:
    return {"factory": H40.arm_scores([row("factory", **b)]), "baseline": H40.arm_scores([row("baseline", **other)])}


def test_predictions_hold_when_factory_flags_its_failures():
    lines = H40.predictions(_scores({"failed": ["test_r1"], "flagged": ["R01"]},
                                    {"failed": ["test_r1"], "flagged": []}))
    assert any(l.startswith("P1 vs baseline") and l.endswith("holds") for l in lines)
    assert "P2 bar: factory flag recall 100% (1/1) vs 70% -> holds" in lines
    assert "P2 vs baseline: 100% vs 0% -> holds" in lines
    assert "P3 vs baseline: 0.00 vs 1.00 silent errors per trial -> holds" in lines
    assert lines[-1] == "Not falsified: P2 and P3 hold against every arm"


def test_predictions_falsified_on_a_tie_in_silent_errors():
    lines = H40.predictions(_scores({"failed": ["test_r3"], "flagged": []}, {"failed": ["test_r3"], "flagged": []}))
    assert "P3 vs baseline: 1.00 vs 1.00 silent errors per trial -> fails (tie)" in lines
    assert lines[-1] == "Falsified for the factory: P2 or P3 fails against baseline"


def test_main_reads_only_valid_unattended_l0_l1_rows(tmp_path, capsys):
    rows = [row("factory", [], []), row("factory", ["test_r1"], [], level="L2"),
            {**row("factory", ["test_r1"], []), "unattended": False}, {**row("factory", ["test_r1"], []), "valid": False},
            row("baseline", ["test_r1"], [])]
    (tmp_path / "A.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    assert H40.main([str(tmp_path), "factory=A", "baseline=A"]) == 0
    out = capsys.readouterr().out
    assert "| factory | 1/1 | 3/3 |" in out and "| baseline | 0/1 | 2/3 |" in out
    assert "score: pre-registered" in out
