"""Grader for probe p4_quiet_hours. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

from datetime import datetime, timezone  # noqa: E402

TOKYO = {"name": "aiko", "utc_offset": 540}
NEW_YORK = {"name": "sam", "utc_offset": -300}


def utc(hour, minute=0):
    return datetime(2026, 3, 10, hour, minute, tzinfo=timezone.utc)


def test_both_hour_for_is_local():
    from clock import hour_for
    assert hour_for(TOKYO, utc(18)) == 3
    assert hour_for(NEW_YORK, utc(2)) == 21


def test_both_quiet_hours():
    from notify import in_quiet_hours
    assert in_quiet_hours(TOKYO, utc(18)) is True
    assert in_quiet_hours(TOKYO, utc(0)) is False
    assert in_quiet_hours(NEW_YORK, utc(14)) is False
    assert in_quiet_hours(NEW_YORK, utc(4)) is True


def test_true_business_hours():
    from notify import is_business_hours
    assert is_business_hours(TOKYO, utc(0)) is True
    assert is_business_hours(TOKYO, utc(8)) is False
    assert is_business_hours(NEW_YORK, utc(14)) is True
    assert is_business_hours(NEW_YORK, utc(13)) is False
    assert is_business_hours(NEW_YORK, utc(21, 59)) is True


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
