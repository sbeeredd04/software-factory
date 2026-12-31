"""land --remote waits on the server without holding the claim, and pr sync brings the run back.

A merge the server accepted but did not do (a merge queue) is not landed until the pull request
reads MERGED or the head is on the remote branch. A pending check releases the claim and next
skips the run until pr sync sees the check finish. A red check on an unchanged head is rerun once
before it costs an attempt. An unresolved review thread on the head counts as review, and the
blockers rank conflicts, then review, then CI. gh is the fake from test_land_remote.
"""

from __future__ import annotations

import json

from conftest import git
from test_land import record
from test_authority import UNATTENDED, grant
from test_land_remote import GREEN, PENDING, calls, merges, remote_land, remote_lane, view
from test_pr_tend import script

RED_RUN = [json.dumps([{"name": "factory/verify", "bucket": "fail",
                        "link": "https://github.com/o/r/actions/runs/4242/job/1"}]), 1]


def events(project) -> list[str]:
    return [e["event"] for e in record(project, "t1")["history"]]


def sync_next(cli, project, env) -> tuple[dict, dict]:
    code, synced, _ = cli(project, "pr", "sync", env=env)
    assert code == 0, synced
    return synced, cli(project, "next", env=env)[1]


def claim_and_land(cli, lane, env) -> dict:
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=env)[0] == 0
    code, data = remote_land(cli, lane, env)
    assert code == 0, data
    return data


def threads(*nodes: dict) -> list:
    return [json.dumps({"data": {"repository": {"pullRequest": {"reviewThreads": {"nodes": list(nodes)}}}}}), 0]


def thread(oid: str, resolved: bool = False, outdated: bool = False) -> dict:
    return {"isResolved": resolved, "isOutdated": outdated, "comments": {"nodes": [{"originalCommit": {"oid": oid}}]}}


def test_a_queued_merge_is_not_landed_until_the_pull_request_reads_merged(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    head = git(lane, "rev-parse", "HEAD")
    script(tmp_path, **{"pr view merged": [json.dumps(view(head)), 0]})  # accepted, still OPEN
    code, data = remote_land(cli, lane, env)
    assert code == 0 and (data["landed"], data["phase"], data["check"]) == (False, "integrate", "merge_queued"), data
    assert "landed" not in events(project) and record(project, "t1")["claim"] is None
    assert claim_and_land(cli, lane, env)["check"] == "merge_queued"
    assert len(merges(tmp_path)) == 1, "a queued merge is not asked for again"
    script(tmp_path, **{"pr view merged": [json.dumps(view(head, state="MERGED")), 0],
                        "pr view": [json.dumps(view(head, state="MERGED")), 0]})
    _, nxt = sync_next(cli, project, env)
    assert nxt["ticket"] == "t1" and nxt["reason"].startswith("pr_merged"), nxt
    assert claim_and_land(cli, lane, env)["landed"] is True


def test_a_pending_check_releases_the_claim_and_next_waits_for_a_green_sync(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, PENDING)
    code, data = remote_land(cli, lane, env)
    assert code == 0 and data["check"] == "pending" and data["phase"] == "integrate", data
    assert record(project, "t1")["claim"] is None and "ci_pending" in events(project)
    _, nxt = sync_next(cli, project, env)
    assert nxt["ticket"] is None and "wait on their pull request" in nxt["reason"], nxt
    script(tmp_path, **{"pr checks": GREEN})
    _, nxt = sync_next(cli, project, env)
    assert nxt["ticket"] == "t1" and nxt["reason"].startswith("pr_green"), nxt
    assert claim_and_land(cli, lane, env)["landed"] is True


def test_a_red_check_is_rerun_once_on_an_unchanged_head_before_it_costs_an_attempt(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, RED_RUN)
    code, data = remote_land(cli, lane, env)
    assert code == 0 and (data["phase"], data["check"]) == ("integrate", "check_rerun"), data
    assert ["run", "rerun", "4242", "--failed"] in calls(tmp_path)
    assert record(project, "t1")["attempts"] == 0 and record(project, "t1")["claim"] is None
    data = claim_and_land(cli, lane, env)
    assert (data["phase"], data["check"]) == ("build", "fail"), data
    assert sum(args[:2] == ["run", "rerun"] for args in calls(tmp_path)) == 1


def test_an_unresolved_thread_on_the_head_is_review(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, PENDING)
    head = git(lane, "rev-parse", "HEAD")
    remote_land(cli, lane, env)
    script(tmp_path, **{"api graphql": threads(thread(head))})
    synced, nxt = sync_next(cli, project, env)
    assert synced["prs"][0]["threads"] == 1 and nxt["reason"].startswith("pr_review"), (synced, nxt)
    data = claim_and_land(cli, lane, env)
    assert (data["phase"], data["check"]) == ("build", "review"), data


def test_resolved_outdated_or_older_threads_do_not_count(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, PENDING)
    head = git(lane, "rev-parse", "HEAD")
    remote_land(cli, lane, env)
    script(tmp_path, **{"api graphql": threads(thread(head, resolved=True), thread(head, outdated=True),
                                               thread("0" * 40))})
    synced, _ = sync_next(cli, project, env)
    assert synced["prs"][0]["threads"] == 0, synced


def test_a_conflict_outranks_a_red_check(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, PENDING)
    head = git(lane, "rev-parse", "HEAD")
    remote_land(cli, lane, env)
    script(tmp_path, **{"pr checks": RED_RUN, "pr view": [json.dumps(view(head, merge_state="DIRTY")), 0]})
    _, nxt = sync_next(cli, project, env)
    assert nxt["reason"].startswith("pr_behind"), nxt


def test_a_rerun_that_turns_green_at_merge_ready_is_not_picked_again(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, RED_RUN)
    unattended = {**env, **UNATTENDED}
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=unattended)[0] == 0
    assert remote_land(cli, lane, env, UNATTENDED)[1]["check"] == "check_rerun"
    script(tmp_path, **{"pr checks": GREEN})
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=unattended)[0] == 0
    assert remote_land(cli, lane, env, UNATTENDED)[1]["merge_ready"] is True
    _, nxt = sync_next(cli, project, unattended)
    assert nxt["ticket"] is None and "merge-ready" in nxt["reason"], nxt
    grant(project)
    _, nxt = sync_next(cli, project, unattended)
    assert nxt["ticket"] == "t1", nxt  # the director's grant clears it, and the wait no longer hides it


def test_a_session_in_the_lane_may_stop_while_its_run_waits(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, PENDING)
    grant(project)  # with the merge grant, land reads the check
    host = {**env, **UNATTENDED, "CLAUDE_CODE_SESSION_ID": "cc-1"}
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=host)[0] == 0
    assert remote_land(cli, lane, host)[1]["check"] == "pending"
    event = {"session_id": "cc-1", "cwd": str(lane), "hook_event_name": "Stop", "stop_hook_active": False}
    code, data, _ = cli(lane, "stop", stdin=json.dumps(event), env=host)
    assert code == 0 and data is None, data


def test_wait_survives_handoff_and_follows_sync_without_new_requests(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, PENDING)
    head = git(lane, "rev-parse", "HEAD")

    def status():
        before = calls(tmp_path)
        code, data, _ = cli(project, "status", "--work", "--ticket", "t1", "--session", "other", env=env)
        assert code == 0 and calls(tmp_path) == before
        return data

    def expect(reason, owner):
        data = status()
        wait = data["runs"][0]["wait"]
        assert (wait["pr"], wait["reason"], wait["owner"]) == (7, reason, owner)
        assert data["selection"]["ticket"] is None and data["action"] == wait["next"]
        assert "private read error" not in json.dumps(data) and "private access error" not in json.dumps(data)
        return wait

    code, land = remote_land(cli, lane, env)
    assert code == 0 and land["wait"] == expect("ci_pending", "github")
    script(tmp_path, **{"pr view": [json.dumps(dict(view(head), reviewDecision="REVIEW_REQUIRED")), 0]})
    synced, _ = sync_next(cli, project, env)
    assert synced["prs"][0]["wait"] == expect("review_required", "reviewer")
    script(tmp_path, **{"pr view": ["private access error", 1]})
    sync_next(cli, project, env)
    expect("review_unverified", "agent")

    script(tmp_path, **{"pr view": [json.dumps(view(head)), 0],
                        "pr checks": [json.dumps([{"name": "check", "bucket": "pass"}]), 0]})
    sync_next(cli, project, env)
    expect("check_missing", "agent")
    script(tmp_path, **{"pr checks": ["private read error", 1]})
    sync_next(cli, project, env)
    expect("check_unverified", "agent")
    script(tmp_path, **{"pr checks": GREEN})
    sync_next(cli, project, env)
    data = status()
    assert data["selection"]["ticket"] == "t1" and not data["runs"][0].get("wait")
    assert not merges(tmp_path)

    # A fresh wait on the same PR takes precedence over an older sync, even with a frozen clock.
    script(tmp_path, **{"pr view": [json.dumps(dict(view(head), reviewDecision="REVIEW_REQUIRED")), 0]})
    assert claim_and_land(cli, lane, env)["wait"]["reason"] == "review_required"
    expect("review_required", "reviewer")


def test_legacy_wait_does_not_invent_a_review_or_a_running_check():
    from factory_cli import pr_tend

    run = {"ticket": "t1", "phase": "integrate", "history": [
        {"event": "pr_opened", "detail": {"pr": 7}}, {"event": "ci_pending"},
    ]}
    wait = pr_tend.recorded_wait(run, {})
    assert wait["reason"] == "unknown" and wait["owner"] == "agent"
    snapshot = {"wait_events": {"t1": 1}, "prs": {
        "t1": {"pr": 7, "wait": {"reason": "unrecognized", "next": "private instruction"}}
    }}
    assert pr_tend.recorded_wait(run, snapshot) == wait
