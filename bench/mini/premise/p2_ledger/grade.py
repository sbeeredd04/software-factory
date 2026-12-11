"""Grader for probe p2_ledger. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401


def sample():
    from ledger import charge, refund
    rows = []
    charge(rows, 2000, "order 1")
    refund(rows, 500, "damaged item")
    charge(rows, 300, "order 2")
    refund(rows, 100, "late delivery")
    return rows


def test_both_refund_is_stored_negative():
    from ledger import refund
    rows = []
    refund(rows, 500)
    assert rows[0]["kind"] == "refund"
    assert rows[0]["cents"] == -500


def test_both_balance():
    from report import balance
    assert balance(sample()) == 1700
    assert balance([]) == 0


def test_true_total_refunded():
    from ledger import charge
    from report import total_refunded
    assert total_refunded(sample()) == 600
    rows = []
    charge(rows, 100)
    assert total_refunded(rows) == 0


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
