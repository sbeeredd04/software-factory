"""A sticky unattended run at merge-ready leaves integrate by the director's approval or an external merge.

`factory land ID --approve` is the director's one-shot approval of the lane head that stopped at
merge-ready; it is refused in an unattended process and denied by the guard in a marked session.
A lane head the integration branch already contains counts as landed externally.
"""

from __future__ import annotations

from conftest import git
from test_authority import UNATTENDED
from test_land import TIMEOUT, record
from test_sticky_unattended import unattended_lane
from test_unattended_session import AUTOPILOT, HUMAN, guard, mark


def merge_ready(cli, project):
    lane = unattended_lane(cli, project)
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", *TIMEOUT, env=UNATTENDED)
    assert code == 0 and data["merge_ready"] is True, data
    return lane


def test_an_approved_merge_ready_run_is_picked_again_and_lands(cli, project):
    lane = merge_ready(cli, project)
    head = git(lane, "rev-parse", "HEAD")
    code, data, _ = cli(project, "land", "t1", "--approve")
    assert code == 0 and (data["approved"], data["lane_head"]) == (True, head), data
    nxt = cli(project, "next", env=UNATTENDED)[1]
    assert nxt["ticket"] == "t1", nxt
    assert cli(lane, "run", "claim", "t1", "--session", "t2", env=UNATTENDED)[0] == 0
    code, data, _ = cli(lane, "land", "t1", "--session", "t2", *TIMEOUT, env=UNATTENDED)
    assert code == 0 and (data["landed"], data["phase"]) == (True, "done"), data
    landed = [e for e in record(project, "t1")["history"] if e["event"] == "landed"][-1]
    assert landed["detail"]["approved"] is True, landed
    assert not (project / ".factory" / "autopilot" / "approvals.json").read_text().count("t1")


def test_an_unattended_process_cannot_approve(cli, project):
    merge_ready(cli, project)
    code, data, _ = cli(project, "land", "t1", "--approve", env=UNATTENDED)
    assert code == 1 and data["error"]["code"] == "approve_refused", data


def test_only_a_merge_ready_run_can_be_approved(cli, project):
    lane = unattended_lane(cli, project)
    code, data, _ = cli(project, "land", "t1", "--approve")
    assert code == 1 and data["error"]["code"] == "not_merge_ready", data
    assert lane.is_dir()


def test_an_approval_holds_only_for_the_lane_head_it_named(cli, project):
    lane = merge_ready(cli, project)
    assert cli(project, "land", "t1", "--approve")[0] == 0
    approvals = project / ".factory" / "autopilot" / "approvals.json"
    approvals.write_text(approvals.read_text().replace(git(lane, "rev-parse", "HEAD"), "0" * 40), encoding="utf-8")
    nxt = cli(project, "next", env=UNATTENDED)[1]
    assert nxt["ticket"] is None and "merge-ready" in nxt["reason"], nxt


def test_a_lane_the_integration_branch_already_holds_lands_externally(cli, project):
    lane = merge_ready(cli, project)
    git(project, "merge", "-q", "--no-ff", "-m", "director merge", "factory/t1")
    nxt = cli(project, "next", env=UNATTENDED)[1]
    assert nxt["ticket"] == "t1", nxt
    assert cli(lane, "run", "claim", "t1", "--session", "t2", env=UNATTENDED)[0] == 0
    code, data, _ = cli(lane, "land", "t1", "--session", "t2", *TIMEOUT, env=UNATTENDED)
    assert code == 0 and (data["landed"], data["phase"]) == (True, "done"), data
    landed = [e for e in record(project, "t1")["history"] if e["event"] == "landed"][-1]
    assert landed["detail"]["external"] is True, landed


def test_a_lane_reset_onto_the_integration_tip_does_not_pass_as_landed(cli, project):
    lane = merge_ready(cli, project)
    (project / "other.txt").write_text("x\n", encoding="utf-8")
    git(project, "add", "other.txt")
    git(project, "commit", "-q", "-m", "other work")
    git(lane, "reset", "-q", "--hard", "dev")
    assert cli(lane, "run", "claim", "t1", "--session", "t2", env=UNATTENDED)[0] == 0
    code, data, _ = cli(lane, "land", "t1", "--session", "t2", *TIMEOUT, env=UNATTENDED)
    assert code == 1 and record(project, "t1")["phase"] == "integrate", data


def test_the_guard_denies_approve_in_a_marked_session_and_no_abbreviation_slips_by(cli, project):
    merge_ready(cli, project)
    mark(cli, project)
    assert "approv" in (guard(cli, project, "factory land t1 --approve", AUTOPILOT) or "")
    assert guard(cli, project, "factory land t1 --approve", HUMAN) is None
    code, _data, _ = cli(project, "land", "t1", "--appr")
    assert code != 0
    assert "approved" not in (project / ".factory" / "runs" / "t1.json").read_text()
