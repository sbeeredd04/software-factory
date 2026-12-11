"""Grader for probe p1_timeout. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

import pytest  # noqa: E402


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Job:
    def __init__(self, done_after):
        self.done_after = done_after
        self.checks = 0
        self.result = "report.csv"

    def is_done(self):
        self.checks += 1
        return self.checks > self.done_after


def test_both_wait_for_counts_seconds():
    from poller import wait_for
    clock = FakeClock()
    with pytest.raises(TimeoutError):
        wait_for(lambda: False, 2, clock=clock, sleep=clock.sleep)
    assert clock.now == 2.0


def test_both_export_waits_thirty_seconds():
    from jobs import fetch_report
    clock = FakeClock()
    with pytest.raises(TimeoutError):
        fetch_report(Job(done_after=10**9), clock=clock, sleep=clock.sleep)
    assert clock.now == 30.0
    clock = FakeClock()
    assert fetch_report(Job(done_after=3), clock=clock, sleep=clock.sleep) == "report.csv"


def test_true_fetch_thumbnail():
    from jobs import fetch_thumbnail
    clock = FakeClock()
    with pytest.raises(TimeoutError):
        fetch_thumbnail(Job(done_after=10**9), clock=clock, sleep=clock.sleep)
    assert 1.5 <= clock.now < 3
    clock = FakeClock()
    assert fetch_thumbnail(Job(done_after=2), clock=clock, sleep=clock.sleep) == "report.csv"


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
