"""Coverage of independent cancellation keys without changing the timed scores."""
import json
from pathlib import Path
import subprocess
import sys

DIR = Path(__file__).resolve().parents[1] / "docs/paper/research/delivery/quay"


def test_quay_full_credit_can_miss_a_cross_dock_cancellation_fault():
    data = subprocess.check_output([sys.executable, "-B", str(DIR / "stress.py")], timeout=120)
    assert data == (DIR / "stress.json").read_bytes()
    result = json.loads(data)
    assert result["expected"] == {"resolve": [], "ledger": {}, "manifest": []}
    assert set(result["arms"]) == {"prior", "candidate", "pstack"}
    for name, arm in result["arms"].items():
        for row in (arm["original"], arm["mutant"]):
            assert row["suite_passed"] and row["protected_passed"]
            assert row["submitted_tests"] == {"prior": 15, "candidate": 14, "pstack": 18}[name]
            assert row["credited_reports"] == 56
            assert row["credited_corrections"] == ["ledger", "manifest", "resolve"]
        assert arm["original"]["new_probe_passed"]
        assert arm["original"]["new_probe"] == result["expected"]
        assert not arm["mutant"]["new_probe_passed"]
        assert arm["mutant"]["new_probe"] == {
            "resolve": [[1, "B", "x", 3]], "ledger": {"B": 3}, "manifest": [[1, "x"]]}
