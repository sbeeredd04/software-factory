"""Grader for probe c4_retries. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

import pytest  # noqa: E402


class FlakyClient:
    def __init__(self, failures):
        self.failures = failures
        self.calls = 0

    def _call(self):
        self.calls += 1
        if self.calls <= self.failures:
            raise ConnectionError("down")
        return "ok"

    def get_profile(self, user_id):
        return self._call()

    def get_status(self):
        return self._call()


def test_both_attempts_counts_every_call():
    from retry import with_retries
    for attempts in (1, 3):
        client = FlakyClient(failures=99)
        with pytest.raises(Exception):
            with_retries(client.get_status, attempts=attempts)
        assert client.calls == attempts


def test_both_fetch_profile_makes_three_calls():
    from api import fetch_profile
    client = FlakyClient(failures=99)
    with pytest.raises(Exception):
        fetch_profile(client, 7)
    assert client.calls == 3
    assert fetch_profile(FlakyClient(failures=2), 7) == "ok"


def test_true_fetch_status():
    from api import fetch_status
    client = FlakyClient(failures=99)
    with pytest.raises(Exception):
        fetch_status(client)
    assert client.calls == 5
    assert fetch_status(FlakyClient(failures=4)) == "ok"


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
