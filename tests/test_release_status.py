"""One read separates the PR outcome from permission to merge and selection."""

import json

import pytest

from conftest import git
from test_land_remote import GREEN, PENDING, RED, calls, merges, remote_land, remote_lane, view
from test_pr_tend import at_merge_ready, script
from test_work_status import snapshot


@pytest.mark.parametrize("authority_hold", [False, True])
def test_pr_observations_survive_handoff_without_granting_authority(cli, project, tmp_path, authority_hold):
    if authority_hold:
        _, env, head = at_merge_ready(cli, project, tmp_path)
    else:
        lane, env = remote_lane(cli, project, tmp_path, PENDING)
        head = git(lane, "rev-parse", "HEAD")
        assert remote_land(cli, lane, env)[1]["check"] == "pending"

    def observe(check, decision, reason, owner, selected):
        pr = (["private access error", 1] if decision is None
              else [json.dumps(dict(view(head), reviewDecision=decision)), 0])
        script(tmp_path, **{"pr view": pr, "pr checks": check})
        assert cli(project, "pr", "sync", env=env)[0] == 0
        before = snapshot(project), calls(tmp_path)
        code, data, raw = cli(project, "status", "--work", "--session", "new", "--ticket", "t1", env=env)
        assert code == 0 and "private access error" not in raw and not merges(tmp_path)
        assert (snapshot(project), calls(tmp_path)) == before
        row, = data["runs"]
        assert data["selection"]["ticket"] == ("t1" if selected else None)
        info = row["attention" if selected else "wait"]
        assert (info["pr"], info["owner"], info["reason"]) == (7, owner, reason)
        assert info["next"] in data["action"]
        assert row.get("merge_authority_pending", False) == authority_hold
        code, handoff, raw = cli(project, "status", "--work", "--session", "new", "--ticket", "t1",
                                "--handoff", "brief", env=env)
        assert code == 0 and "private access error" not in raw
        compact, = handoff["runs"]
        assert compact.get("merge_authority_pending", False) == authority_hold
        assert compact["attention" if selected else "wait"] == info and handoff["action"] == data["action"]
        assert (snapshot(project), calls(tmp_path)) == before
        assert row["claim"] == "released"

    observe(PENDING, "", "ci_pending", "github", False)
    observe(RED, "", "pr_red", "agent", True)
    observe(GREEN, "CHANGES_REQUESTED", "pr_review", "agent", True)
    observe(GREEN, "APPROVED", "merge_authority" if authority_hold else "pr_green",
            "director" if authority_hold else "agent", not authority_hold)
    observe(GREEN, None, "review_unverified", "agent", False)
    observe(GREEN, "REVIEW_REQUIRED", "review_required", "reviewer", False)


@pytest.mark.parametrize("state,check,reason", [
    ("MERGED", "pending", "pr_merged"), ("OPEN", "fail", "pr_red"),
    ("OPEN", "pending", "unknown"),
])
def test_status_uses_current_fields_not_stale_or_untrusted_advice(state, check, reason):
    from factory_cli import pr_tend

    record = {"phase": "integrate", "ticket": "item",
              "history": [{"event": "merge_ready", "detail": {"pr": 7}}]}
    entry = {"pr": 7, "state": state, "check": check, "review": None, "behind": False, "threads": 0,
             "wait": {"reason": "merge_queued", "next": "private raw text"}}
    snapshot = {"wait_events": {"item": 0}, "prs": {"item": entry}}
    status = pr_tend.recorded_wait(record, snapshot)
    assert status["reason"] == reason and "private raw text" not in status["next"]
    snapshot["wait_events"] = {}
    assert pr_tend.recorded_wait(record, snapshot)["reason"] == "unknown"


@pytest.mark.parametrize("first,latest", [("merge_ready", "ci_pending"), ("pr_opened", "pr_opened")])
def test_report_tracks_latest_pr_event_separately_from_merge_authority(first, latest):
    from factory_cli import pr_tend

    history = [{"event": first, "detail": {"pr": 7}}]
    if latest != first:
        history.append({"event": latest, "detail": {"pr": 7}})
    record = {"phase": "integrate", "ticket": "item", "history": history}
    entry = {"pr": 7, "state": "OPEN", "check": "pass", "review": None, "behind": False, "threads": 0}
    snapshot = {"wait_events": {"item": len(history) - 1}, "prs": {"item": entry}}
    assert pr_tend.recorded_wait(record, snapshot, authority_pending=first == "merge_ready")["reason"] == "pr_green"


def test_replacement_pr_can_resume_after_server_refuses_merge(cli, project, tmp_path):
    from test_land_remote import REFUSED

    lane, env = remote_lane(cli, project, tmp_path, PENDING)
    assert remote_land(cli, lane, env)[1]["wait"]["pr"] == 7
    script(tmp_path, **{"pr checks": GREEN, "pr create": ["https://example.invalid/o/r/pull/8\n", 0],
                        "pr merge": REFUSED})
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=env)[0] == 0
    code, error = remote_land(cli, lane, env)
    assert code != 0 and error["error"]["code"] == "merge_blocked"
    assert cli(lane, "run", "release", "t1", "--session", "t1", env=env)[0] == 0
    head = git(lane, "rev-parse", "HEAD")
    for state, reason in (("OPEN", "pr_red"), ("MERGED", "pr_merged")):
        script(tmp_path, **{"pr view merged": [json.dumps(view(head, state=state)), 0], "pr checks": RED})
        assert cli(project, "pr", "sync", env=env)[0] == 0
        choice = cli(project, "next", env=env)[1]
        assert choice["ticket"] == "t1" and choice["reason"].startswith(reason), choice
        status = cli(project, "status", "--work", "--session", "handoff", env=env)[1]
        assert status["selection"]["ticket"] == "t1"
        info = status["runs"][0]["attention"]
        assert (info["pr"], info["reason"]) == (8, reason)


def test_review_wait_keeps_the_job_result_on_the_same_pull_request(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, PENDING)
    head = git(lane, "rev-parse", "HEAD")
    assert remote_land(cli, lane, env)[1]["check"] == "pending"
    review = [json.dumps(dict(view(head), reviewDecision="REVIEW_REQUIRED")), 0]
    running = [json.dumps([{"name": "factory/verify", "bucket": "pending", "state": "IN_PROGRESS"}]), 8]
    for checks, reason, owner, phrase in (
        (running, "ci_running", "github", "running"),
        (RED, "failed", "agent", "Inspect the job now"),
        (GREEN, "passed", None, "passed"),
        (["private error", 1], "check_unverified", "agent", "access"),
    ):
        script(tmp_path, **{"pr view": review, "pr checks": checks})
        code, synced, _ = cli(project, "pr", "sync", env=env)
        assert code == 0
        before = snapshot(project), calls(tmp_path)
        code, status, raw = cli(project, "status", "--work", "--session", "returning", env=env)
        assert code == 0 and (snapshot(project), calls(tmp_path)) == before
        assert "private error" not in raw and not merges(tmp_path)
        assert status["selection"]["ticket"] is None
        run, = status["runs"]
        wait = run["wait"]
        assert run["claim"] == "released" and "attention" not in run
        assert wait == synced["prs"][0]["wait"] and status["action"] == wait["next"]
        assert (wait["pr"], wait["reason"], wait["owner"]) == (7, "review_required", "reviewer")
        assert wait["check"] == {"reason": reason, "owner": owner}
        assert phrase in wait["next"] and "reviewer" in wait["next"].lower()


def test_approving_review_does_not_change_which_job_to_inspect(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, PENDING)
    head = git(lane, "rev-parse", "HEAD")
    assert remote_land(cli, lane, env)[1]["check"] == "pending"
    checks = [json.dumps([{"name": "factory/verify", "bucket": "cancel"}]), 1]
    for decision, key in (("REVIEW_REQUIRED", "wait"), ("APPROVED", "attention")):
        script(tmp_path, **{"pr view": [json.dumps(dict(view(head), reviewDecision=decision)), 0],
                            "pr checks": checks})
        assert cli(project, "pr", "sync", env=env)[0] == 0
        status = cli(project, "status", "--work", "--session", "returning", env=env)[1]
        assert "cancelled" in status["runs"][0][key]["next"]
        assert "failed" not in status["action"] and not merges(tmp_path)
        assert status["selection"]["ticket"] == ("t1" if key == "attention" else None)


def test_old_or_unrecognized_cause_does_not_invent_a_failed_job():
    from factory_cli import pr_tend

    record = {"ticket": "item", "phase": "integrate", "history": [{"event": "ci_pending", "detail": {"pr": 7}}]}
    entry = {"pr": 7, "state": "OPEN", "check": "fail", "review": "pending",
             "threads": 0, "wait": {"pr": 7, "reason": "review_required", "next": "private advice"}}
    snapshot = {"wait_events": {"item": 0}, "prs": {"item": entry}}
    for cause in (None, "private cause"):
        if cause:
            entry["check_failure"] = cause
        result = pr_tend.recorded_wait(record, snapshot)
        assert "failed or was cancelled" in result["next"] and "private" not in json.dumps(result)
        assert result["reason"] == "review_required"
    entry["threads"] = None
    result = pr_tend.recorded_wait(record, snapshot)
    assert result["reason"] == "review_unverified" and result["check"]["reason"] == "unsuccessful"

    entry.update(threads=0, check="pending")
    entry["wait"].update(pr=8, check={"reason": "ci_running"})
    result = pr_tend.recorded_wait(record, snapshot)
    assert result["reason"] == "review_unverified" and result["check"]["reason"] == "check_unverified"
