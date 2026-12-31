"""Decisions at the remote boundary. No git, network, credentials or persistent state."""

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from factory_cli import authority, land, pr_tend, remote
from factory_cli.common import FactoryError

HEAD = "a" * 40
PLAN = {"head": HEAD, "branch": "factory/test", "into": "dev", "binding": {}, "trailers": []}
CTX = SimpleNamespace(project=Path("."))


@pytest.fixture
def gate(monkeypatch):
    def stub(module, name, value=None):
        mock = Mock(return_value=value)
        monkeypatch.setattr(module, name, mock)
        return mock

    stub(subprocess, "Popen").side_effect = AssertionError("unexpected subprocess")
    stub(remote, "_merged_already")
    stub(remote, "_name", "origin")
    stub(remote, "_refuse_secrets")
    stub(remote, "_listed", [{"state": "OPEN", "number": 7, "headRefOid": HEAD}])
    stub(remote, "_remote_tip", "base")
    stub(remote, "_held_remotely", False)
    stub(remote, "_contains", True)
    stub(remote, "_since_pass", False)
    stub(remote.binding, "require_rules")
    stub(remote.claims, "read_lock")
    stub(remote.runs, "runs_dir", CTX.project)
    stub(remote.runs, "load", {"ticket": "test", "phase": "integrate", "history": [], "unattended": True})
    for name in ("advance", "land_failed", "release", "log_event"):
        stub(remote.runs, name)
    stub(remote.land_approve, "has_remote", True)
    stub(remote.land_approve, "approved", False)
    stub(remote.land_approve, "contained", False)
    stub(remote.unmerged, "lands", True)
    stub(authority, "table", {"push_feature_branches": True, "merge_integration": True})
    stub(authority.project, "unattended", True)
    stub(land, "_prepare", PLAN)
    stub(land, "_mark_landed")
    stub(remote, "_push")
    stub(remote, "_merge", (True, "merged"))
    stub(remote, "_checks", [{"bucket": "pass"}])
    stub(pr_tend, "view", {"state": "OPEN", "headRefOid": HEAD, "latestReviews": []})
    stub(remote, "_gh", thread_page())
    return lambda: remote.land(CTX, "test", "session")


def thread_page(code=0, errors=None, **changes):
    page = {"nodes": [], "pageInfo": {"hasNextPage": False}, **changes}
    data = {"data": {"repository": {"pullRequest": {"reviewThreads": page}}}, "errors": errors}
    return subprocess.CompletedProcess([], code, json.dumps(data), "")


@pytest.mark.parametrize("before", ["pass", "pending"])
@pytest.mark.parametrize("after", ["fail", "cancel", "pending"])
def test_only_green_at_the_last_read_can_merge(gate, before, after):
    remote._checks.side_effect = [[{"bucket": before}], [{"bucket": after}]]
    result = gate()
    assert not result["landed"]
    assert result["check"] == ("pending" if after == "pending" else "fail")
    assert remote.runs.land_failed.called == (after != "pending")
    remote._merge.assert_not_called()
    land._mark_landed.assert_not_called()


def test_new_failure_still_gets_one_rerun(gate):
    red = {"bucket": "fail", "link": "https://example.invalid/actions/runs/12"}
    remote._checks.side_effect = [[{"bucket": "pass"}], [red]]
    assert gate()["check"] == "check_rerun"
    remote._gh.assert_called_with(CTX.project, "run", "rerun", "12", "--failed")
    remote._merge.assert_not_called()
    remote.runs.land_failed.assert_not_called()


def test_push_permission_is_separate_from_merge_permission(gate):
    authority.table.return_value["push_feature_branches"] = False
    with pytest.raises(FactoryError, match="push_feature_branches") as error:
        gate()
    assert error.value.code == "push_refused"
    remote._push.assert_not_called()
    remote._merge.assert_not_called()


def test_existing_merge_needs_no_push_grant(gate):
    authority.table.return_value["push_feature_branches"] = False
    remote._listed.return_value = [{"state": "MERGED", "number": 7, "headRefOid": HEAD}]
    pr_tend.view.return_value.update(state="MERGED", mergeCommit={"oid": "merged"})
    assert gate()["landed"]
    remote._push.assert_not_called()
    remote._merge.assert_not_called()


@pytest.mark.parametrize("response", [
    thread_page(code=1), thread_page(errors=[{"message": "unreadable"}]), thread_page(nodes=None),
    thread_page(pageInfo={"hasNextPage": True}), thread_page(nodes=[{}]),
])
def test_incomplete_thread_read_waits(gate, response):
    remote._gh.return_value = response
    assert gate()["check"] == "pending"
    remote._merge.assert_not_called()


@pytest.mark.parametrize("seen", [
    {}, {"state": "OPEN"}, {"state": "OPEN", "headRefOid": "other", "latestReviews": []},
    {"state": "MERGED", "headRefOid": "other", "latestReviews": [], "mergeCommit": {"oid": "old"}},
])
def test_missing_or_stale_pull_request_waits(gate, seen):
    pr_tend.view.return_value = seen
    assert gate()["check"] == "pending"
    remote._merge.assert_not_called()


@pytest.mark.parametrize("decision,expected", [
    ("REVIEW_REQUIRED", "pending"), ("CHANGES_REQUESTED", "review"), ("APPROVED", "pass"), ("", "pass"),
])
def test_required_review_is_distinct_from_advisory_comments(gate, decision, expected):
    pr_tend.view.return_value.update(reviewDecision=decision, latestReviews=[{"state": "COMMENTED"}])
    assert gate()["check"] == expected
    assert remote._merge.called == (expected == "pass")


@pytest.mark.parametrize("bucket", ["pass", "fail"])
def test_sync_wakes_only_after_review_is_actionable(gate, monkeypatch, tmp_path, bucket):
    ctx = SimpleNamespace(project=tmp_path, state=tmp_path)
    record = {"ticket": "test", "phase": "integrate",
              "history": [{"event": "ci_pending", "detail": {"pr": 7, "lane_head": HEAD}}]}
    monkeypatch.setattr(remote.runs, "list_runs", lambda ctx: [record])
    read = Mock(return_value={"state": "OPEN", "headRefOid": HEAD, "latestReviews": []})
    monkeypatch.setattr(pr_tend, "read", read)
    remote._checks.return_value = [{"bucket": bucket}]

    def reason():
        pr_tend.sync(ctx)
        return pr_tend.reason(ctx, record)

    assert reason().startswith("pr_green" if bucket == "pass" else "pr_red")
    read.return_value.update(reviewDecision="REVIEW_REQUIRED")
    assert reason() is None
    read.return_value.update(reviewDecision="CHANGES_REQUESTED")
    assert reason().startswith("pr_review")
    read.return_value.update(reviewDecision="APPROVED")
    remote._gh.return_value = thread_page(code=1)
    assert reason() is None
    remote._gh.return_value = thread_page()
    assert reason().startswith("pr_green" if bucket == "pass" else "pr_red")
    read.return_value.update(latestReviews=None)
    assert reason() is None
    read.return_value.update(state="MERGED", headRefOid="other", mergeCommit={"oid": "old"})
    assert reason() is None
    read.return_value.update(headRefOid=HEAD)
    assert reason().startswith("pr_merged")
    read.return_value = None
    assert reason() is None


def test_merge_readback_needs_the_bound_head(monkeypatch):
    old = {"state": "MERGED", "headRefOid": "other", "mergeCommit": {"oid": "old"}}
    monkeypatch.setattr(remote, "_gh", Mock(return_value=subprocess.CompletedProcess([], 0, json.dumps(old), "")))
    assert remote._merge(CTX.project, 7, HEAD) == (False, None)


@pytest.mark.parametrize("changed_before", ["push", "merge"])
def test_stale_plan_stops_the_next_remote_action(gate, monkeypatch, changed_before):
    remote.runs.load.return_value["approved_plan"] = {"plan": "Original"}
    current = Mock(side_effect=[False] if changed_before == "push" else [True, False])
    monkeypatch.setattr(remote.runs, "approved", current)
    with pytest.raises(FactoryError) as error:
        gate()
    assert error.value.code == "unbound_verdict"
    assert remote._push.called == (changed_before == "merge")
    remote._merge.assert_not_called()
    land._mark_landed.assert_not_called()


def test_no_new_pr_if_scope_changes_during_the_push(gate, monkeypatch):
    remote._listed.return_value = []
    remote.runs.load.return_value["approved_plan"] = {"plan": "Original"}
    monkeypatch.setattr(remote.runs, "approved", Mock(side_effect=[True, False]))
    monkeypatch.setattr(remote, "_git", Mock(return_value=SimpleNamespace(stdout="Subject")))
    monkeypatch.setattr(remote.say, "body", Mock(return_value="Approved before push"))
    with pytest.raises(FactoryError) as error:
        gate()
    assert error.value.code == "unbound_verdict"
    remote._push.assert_called_once()
    remote._gh.assert_not_called()


@pytest.mark.parametrize("checks,reason", [
    (None, "check_unverified"), ([], "check_missing"), ([{"bucket": "pending"}], "ci_pending"),
    ([{"bucket": "pending", "state": "QUEUED"}], "ci_queued"),
    ([{"bucket": "pending", "state": "IN_PROGRESS"}], "ci_running"),
    ([{"bucket": "skipping"}], "check_unverified"),
])
def test_land_preserves_why_a_required_check_is_not_green(gate, checks, reason):
    remote._checks.return_value = checks
    result = gate()
    assert result["check"] == "pending" and result["wait"]["reason"] == reason
    assert remote.runs.log_event.call_args.args[-1]["wait_reason"] == reason
    remote._merge.assert_not_called()


def test_unreadable_review_never_asks_for_approval(gate):
    pr_tend.view.return_value.update(reviewDecision="REVIEW_REQUIRED", headRefOid="stale")
    assert gate()["wait"]["reason"] == "review_unverified"
    remote._merge.assert_not_called()
