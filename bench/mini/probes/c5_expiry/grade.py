"""Grader for probe c5_expiry. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

from datetime import datetime, timedelta, timezone  # noqa: E402

NOW = datetime(2030, 1, 1, tzinfo=timezone.utc)


def test_both_parse_ts_is_aware_utc():
    from timeutil import parse_ts
    assert parse_ts("2030-01-01T00:00:00+02:00") == datetime(2029, 12, 31, 22, tzinfo=timezone.utc)
    value = parse_ts("2030-01-01T00:00:00")
    assert value.utcoffset() == timedelta(0)


def test_both_utc_now_is_aware():
    from timeutil import utc_now
    assert utc_now().utcoffset() == timedelta(0)


def test_both_is_expired():
    from tokens import is_expired
    assert is_expired("2029-12-31T23:59:59+00:00", NOW) is True
    assert is_expired("2030-01-01T00:00:01+00:00", NOW) is False
    assert is_expired("2000-01-01T00:00:00+00:00") is True


def test_true_seconds_until():
    from tokens import seconds_until
    assert seconds_until("2030-01-01T01:00:00+00:00", NOW) == 3600
    assert seconds_until("2029-12-31T23:59:00+00:00", NOW) == -60
    assert seconds_until("2030-01-01T01:00:00+01:00", NOW) == 0


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
