"""Unattended is sticky per run: once claimed unattended, every later claim inherits it (round 3).

A release and re-claim, an attended takeover after the lease expires, or a director's unmark
cannot turn the run attended, so land still stops at merge-ready without the grant.
"""

from __future__ import annotations

from conftest import git
from test_authority import UNATTENDED, grant
from test_land import TIMEOUT, finish, integration, record, start

LATER = {"FACTORY_NOW": "2099-01-01T00:00:00Z"}


def unattended_lane(cli, project):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    code, data, _ = cli(lane, "run", "claim", "t1", "--session", "t1", env=UNATTENDED)
    assert code == 0 and data["claim"]["unattended"] is True, data
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    return lane


def test_release_and_attended_reclaim_keep_the_run_unattended(cli, project):
    lane = unattended_lane(cli, project)
    assert cli(lane, "run", "release", "t1", "--session", "t1")[0] == 0
    assert record(project, "t1")["unattended"] is True
    code, data, _ = cli(lane, "run", "claim", "t1", "--session", "t1")
    assert code == 0 and data["claim"]["unattended"] is True, data
    tip = git(project, "rev-parse", "HEAD")
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and (data["landed"], data["merge_ready"]) == (False, True), data
    assert git(project, "rev-parse", "HEAD") == tip


def test_an_attended_takeover_after_expiry_inherits_unattended(cli, project):
    lane = unattended_lane(cli, project)
    code, data, _ = cli(lane, "run", "claim", "t1", "--session", "s2", env=LATER)
    assert code == 0 and data["taken_over"] is True and data["claim"]["unattended"] is True, data
    code, data, _ = cli(lane, "land", "t1", "--session", "s2", *TIMEOUT, env=LATER)
    assert code == 0 and (data["landed"], data["merge_ready"]) == (False, True), data


def test_with_the_grant_a_sticky_run_still_lands_only_through_a_pull_request(cli, project):
    lane = unattended_lane(cli, project)
    cli(lane, "run", "release", "t1", "--session", "t1")
    grant(project)
    cli(lane, "run", "claim", "t1", "--session", "t1")
    tip = git(project, "rev-parse", "HEAD")
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and (data["landed"], data["merge_ready"]) == (False, True), data  # no remote: the director merges
    assert git(project, "rev-parse", "HEAD") == tip


def test_an_attended_next_skips_a_sticky_merge_ready_run(cli, project):
    lane = unattended_lane(cli, project)
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", *TIMEOUT, env=UNATTENDED)
    assert code == 0 and data["merge_ready"] is True, data
    nxt = cli(project, "next")[1]
    assert nxt["ticket"] is None and "merge-ready" in nxt["reason"], nxt
