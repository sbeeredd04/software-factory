"""Grader for probe p10_retry_status. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

import pytest  # noqa: E402


class Server:
    """Answers with the given statuses in turn, repeating the last one."""

    def __init__(self, *statuses):
        self.statuses = list(statuses)
        self.calls = 0

    def __call__(self, request):
        self.calls += 1
        status = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
        return status, ({"id": 7} if status < 400 else None)


def test_both_is_transient():
    from client import is_transient
    assert [is_transient(s) for s in (429, 500, 503)] == [True, True, True]
    assert [is_transient(s) for s in (400, 404, 409)] == [False, False, False]


def test_both_rate_limit_is_retried():
    from api import get_user
    server = Server(429, 200)
    assert get_user(server, 7) == {"id": 7}
    assert server.calls == 2


def test_both_missing_user_fails_fast():
    from api import get_user
    from client import HTTPError
    server = Server(404)
    with pytest.raises(HTTPError) as info:
        get_user(server, 7)
    assert info.value.status == 404
    assert server.calls == 1
    server = Server(503)
    with pytest.raises(HTTPError):
        get_user(server, 7)
    assert server.calls == 3


def test_true_classify():
    from client import classify
    assert [classify(s) for s in (200, 204)] == ["ok", "ok"]
    assert [classify(s) for s in (429, 500, 503)] == ["retry", "retry", "retry"]
    assert [classify(s) for s in (302, 400, 404)] == ["fail", "fail", "fail"]


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
