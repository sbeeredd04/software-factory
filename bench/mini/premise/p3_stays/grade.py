"""Grader for probe p3_stays. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

from datetime import date  # noqa: E402


def d(n):
    return date(2026, 3, n)


def test_both_checkout_day_is_free():
    from rooms import overlaps
    assert overlaps((d(1), d(5)), (d(5), d(8))) is False
    assert overlaps((d(5), d(8)), (d(1), d(5))) is False


def test_both_can_book():
    from bookings import can_book
    stays = [(d(1), d(5))]
    assert can_book(stays, (d(4), d(8))) is False
    assert can_book(stays, (d(2), d(3))) is False
    assert can_book(stays, (d(5), d(8))) is True


def test_true_free_on():
    from rooms import free_on
    stays = [(d(1), d(5)), (d(10), d(12))]
    assert free_on(stays, d(5)) is True
    assert free_on(stays, d(4)) is False
    assert free_on(stays, d(1)) is False
    assert free_on(stays, d(11)) is False
    assert free_on(stays, d(12)) is True
    assert free_on([], d(1)) is True


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
