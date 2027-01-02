"""PR tending: `factory pr sync` reads each open run's pull request, and `next` acts on what it found.

A red factory/verify, changes requested on the current head, a pull request behind its base, or one
merged by someone else makes `next` pick the run again even at merge-ready (reasons pr_red,
pr_review, pr_behind, pr_merged); `land --remote` then sends it back to build or marks it landed.
gh is the fake from test_land_remote.
"""

from __future__ import annotations

import json
from pathlib import Path

from conftest import git
from test_authority import UNATTENDED
from test_land import record
from test_land_remote import GREEN, RED, merges, remote_land, remote_lane, view
from test_landing_recovery import begin_lane
from test_work_status import snapshot


def at_merge_ready(cli, project: Path, tmp_path: Path, checks: list = GREEN) -> tuple[Path, dict, str]:
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=UNATTENDED)[0] == 0
    code, data = remote_land(cli, lane, env, UNATTENDED)
    assert code == 0 and data["merge_ready"] is True, data
    script(tmp_path, **{"pr checks": checks})
    return lane, env, git(lane, "rev-parse", "HEAD")


def script(tmp_path: Path, **changes) -> None:
    path = tmp_path / "gh.json"
    data = json.loads(path.read_text())
    data.update(changes)
    path.write_text(json.dumps(data), encoding="utf-8")


def sync_then_next(cli, project: Path, env: dict) -> tuple[dict, dict]:
    code, synced, _ = cli(project, "pr", "sync", env={**env, **UNATTENDED})
    assert code == 0, synced
    return synced, cli(project, "next", env={**env, **UNATTENDED})[1]


def test_a_green_pull_request_at_merge_ready_stays_skipped(cli, project, tmp_path):
    _, env, _ = at_merge_ready(cli, project, tmp_path)
    synced, nxt = sync_then_next(cli, project, env)
    assert synced["prs"] == [{"ticket": "t1", "pr": 7, "state": "OPEN", "check": "pass", "review": None,
                              "behind": False, "threads": 0}], synced
    assert nxt["ticket"] is None and "merge-ready" in nxt["reason"], nxt


def test_a_red_check_is_picked_as_pr_red_and_land_sends_it_back_to_build(cli, project, tmp_path):
    lane, env, _ = at_merge_ready(cli, project, tmp_path, RED)
    _, nxt = sync_then_next(cli, project, env)
    assert nxt["ticket"] == "t1" and nxt["reason"].startswith("pr_red"), nxt
    assert cli(lane, "run", "claim", "t1", "--session", "t2", env=UNATTENDED)[0] == 0
    code, data, _ = cli(lane, "land", "t1", "--session", "t2", "--remote", env={**env, **UNATTENDED})
    assert code == 0 and (data["phase"], data["check"]) == ("build", "fail"), data


def test_changes_requested_on_the_head_is_pr_review_and_goes_back_to_build_without_an_attempt(cli, project, tmp_path):
    lane, env, head = at_merge_ready(cli, project, tmp_path)
    review = [{"state": "CHANGES_REQUESTED", "commit": {"oid": head}, "author": {"login": "reviewer"}}]
    script(tmp_path, **{"pr view": [json.dumps(view(head, reviews=review)), 0]})
    _, nxt = sync_then_next(cli, project, env)
    assert nxt["ticket"] == "t1" and nxt["reason"].startswith("pr_review"), nxt
    assert cli(lane, "run", "claim", "t1", "--session", "t2", env=UNATTENDED)[0] == 0
    code, data, _ = cli(lane, "land", "t1", "--session", "t2", "--remote", env={**env, **UNATTENDED})
    assert code == 0 and (data["phase"], data["check"]) == ("build", "review"), data
    assert "gh pr view 7 --comments" in data["next_step"]
    assert record(project, "t1")["attempts"] == 0


def test_only_fresh_review_requests_displace_a_ready_sibling(cli, project, tmp_path):
    _, env, head = at_merge_ready(cli, project, tmp_path)
    sibling = begin_lane(cli, project, "alpha")
    assert cli(sibling, "run", "release", "alpha", "--session", "alpha")[0] == 0
    runs = project / ".factory" / "runs"
    before = snapshot(runs)

    review = dict(view(head), reviewDecision="CHANGES_REQUESTED")
    script(tmp_path, **{"pr view": [json.dumps(review), 0]})
    fresh, nxt = sync_then_next(cli, project, env)
    assert nxt["ticket"] == "t1" and nxt["reason"].startswith("pr_review")
    assert snapshot(runs) == before

    script(tmp_path, **{"pr view": ["", 1]})
    stale, nxt = sync_then_next(cli, project, env)
    assert stale["kept"] == ["t1"] and stale["prs"] == fresh["prs"]
    assert nxt["ticket"] == "alpha"
    assert snapshot(runs) == before and not merges(tmp_path)


def test_a_review_on_an_older_head_does_not_send_the_run_back(cli, project, tmp_path):
    _, env, head = at_merge_ready(cli, project, tmp_path)
    review = [{"state": "CHANGES_REQUESTED", "commit": {"oid": "0" * 40}, "author": {"login": "reviewer"}}]
    script(tmp_path, **{"pr view": [json.dumps(view(head, reviews=review)), 0]})
    synced, nxt = sync_then_next(cli, project, env)
    assert synced["prs"][0]["review"] is None and nxt["ticket"] is None, (synced, nxt)


def test_a_pull_request_behind_its_base_is_pr_behind(cli, project, tmp_path):
    _, env, head = at_merge_ready(cli, project, tmp_path)
    script(tmp_path, **{"pr view": [json.dumps(view(head, merge_state="BEHIND")), 0]})
    _, nxt = sync_then_next(cli, project, env)
    assert nxt["ticket"] == "t1" and nxt["reason"].startswith("pr_behind"), nxt


def test_a_merged_pull_request_is_found_again_rather_than_opened_anew(cli, project, tmp_path):
    lane, env, head = at_merge_ready(cli, project, tmp_path)
    script(tmp_path, **{"pr list": [json.dumps([{"number": 7, "state": "MERGED", "headRefOid": head}]), 0],
                        "pr create": ["GraphQL: No commits between dev and factory/t1\n", 1],
                        "pr view": [json.dumps(view(head, state="MERGED")), 0]})
    assert cli(lane, "run", "claim", "t1", "--session", "t2", env=UNATTENDED)[0] == 0
    code, data, _ = cli(lane, "land", "t1", "--session", "t2", "--remote", env={**env, **UNATTENDED})
    assert code == 0 and (data["landed"], data["pr"]) == (True, 7), data


def test_a_pull_request_merged_elsewhere_is_picked_and_marked_landed(cli, project, tmp_path):
    lane, env, head = at_merge_ready(cli, project, tmp_path)
    script(tmp_path, **{"pr view": [json.dumps(view(head, state="MERGED")), 0]})
    _, nxt = sync_then_next(cli, project, env)
    assert nxt["ticket"] == "t1" and nxt["reason"].startswith("pr_merged"), nxt
    assert cli(lane, "run", "claim", "t1", "--session", "t2", env=UNATTENDED)[0] == 0
    code, data, _ = cli(lane, "land", "t1", "--session", "t2", "--remote", env={**env, **UNATTENDED})
    assert code == 0 and (data["landed"], data["phase"]) == (True, "done"), data
    landed = [e for e in record(project, "t1")["history"] if e["event"] == "landed"][-1]
    assert landed["detail"]["external"] is True and landed["detail"]["pr"] == 7, landed


def test_fresh_merge_ready_supersedes_a_failed_check_from_sync(cli, project, tmp_path):
    lane, env, head = at_merge_ready(cli, project, tmp_path, RED)
    _, nxt = sync_then_next(cli, project, env)
    assert nxt["reason"].startswith("pr_red")
    script(tmp_path, **{"pr checks": GREEN, "pr list": [
        json.dumps([{"number": 7, "state": "OPEN", "headRefOid": head}]), 0]})
    settings = {**env, **UNATTENDED}
    assert cli(lane, "run", "claim", "t1", "--session", "t2", env=settings)[0] == 0
    code, result, _ = cli(lane, "land", "t1", "--session", "t2", "--remote", env=settings)
    assert code == 0 and result["merge_ready"], result

    nxt = cli(project, "next", env=settings)[1]
    assert nxt["ticket"] is None and "merge-ready" in nxt["reason"]
    status = cli(project, "status", "--work", env=settings)[1]
    assert status["runs"][0]["merge_authority_pending"] is True
    assert not status["runs"][0].get("attention")

    script(tmp_path, **{"pr checks": RED})
    assert sync_then_next(cli, project, env)[1]["reason"].startswith("pr_red")
