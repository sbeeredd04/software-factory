"""A new session can distinguish review, running CI and its own work without polling or claiming."""

import json

import pytest

from conftest import git
from test_land import finish, start
from test_land_remote import calls, merges, remote_lane, view
from test_pr_tend import script
from test_work_status import inspect, snapshot


@pytest.mark.parametrize("review, running", [("t1", "t2"), ("t2", "t1")])
def test_mixed_waits_across_sessions(cli, project, tmp_path, review, running):
    checks = [json.dumps([{"name": "factory/verify", "bucket": "pending", "state": "IN_PROGRESS"}]), 8]
    first, env = remote_lane(cli, project, tmp_path, checks)
    second = start(cli, project, "t2", "grep -qx done second.txt")
    finish(cli, second, "t2", {"second.txt": "done\n"})
    waits = {}
    for ticket, lane, pr in (("t1", first, 7), ("t2", second, 8)):
        state = view(git(lane, "rev-parse", "HEAD"))
        if ticket == review:
            state["reviewDecision"] = "REVIEW_REQUIRED"
        script(tmp_path, **{"pr create": [f"https://example.invalid/o/r/pull/{pr}\n", 0],
                            "pr view": [json.dumps(state), 0]})
        code, data, _ = cli(lane, "land", ticket, "--session", ticket, "--remote", env=env)
        assert code == 0 and not data["landed"], data
        wait = waits[ticket] = data["wait"]
        reason, owner = ("review_required", "reviewer") if ticket == review else ("ci_running", "github")
        assert (wait["pr"], wait["reason"], wait["owner"]) == (pr, reason, owner)
    assert not merges(tmp_path)

    def read(session, goal=None):
        scope = ("--ticket", goal) if goal else ()
        before, requests = snapshot(tmp_path), calls(tmp_path)
        status = inspect(cli, project, "--session", session, *scope, env=env)
        assert calls(tmp_path) == requests and snapshot(tmp_path) == before
        rows = {row["ticket"]: row for row in status["runs"]}
        assert status["goal"] == goal
        expected = {goal: waits[goal]} if goal else waits
        assert {key: row["wait"] for key, row in rows.items() if "wait" in row} == expected
        for key in expected:
            assert rows[key]["claim"] == "released" and rows[key]["owner"] is None
        return status

    mixed = read("reader")
    assert mixed["selection"]["ticket"] is None and mixed["action"] == waits[review]["next"]
    third = start(cli, project, "third", "test -f third.txt")
    session = ("--session", "third")
    assert cli(third, "run", "release", "third", *session)[0] == 0
    available = read("relief")
    assert available["selection"]["ticket"] == "third" and available["blocker"] is None
    assert "checkout" in available["action"].lower()
    for ticket in (review, running):
        scoped = read("relief", ticket)
        assert [r["ticket"] for r in scoped["runs"]] == [ticket]
        assert scoped["selection"]["ticket"] is None and scoped["action"] == waits[ticket]["next"]

    question = "Private tradeoff?"
    assert cli(third, "run", "claim", "third", *session)[0] == 0
    assert cli(third, "run", "advance", "third", "parked", *session, "--question", question)[0] == 0
    assert cli(third, "run", "release", "third", *session)[0] == 0
    parked = read("successor")
    assert parked["selection"]["ticket"] is None and "decision" in parked["action"].lower()
    assert [r["ticket"] for r in parked["runs"] if r["question_pending"]] == ["third"]
    assert question not in json.dumps(parked) and "sstack run show third" in parked["action"]
