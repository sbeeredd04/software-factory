"""A sticky unattended run at merge-ready leaves integrate by the director's approval or an external merge.

Unattended landing is remote-only: an approval lets land --remote merge the pull request on a green
factory/verify, and a local land refuses (remote_required). With no remote there is nothing to
approve; the director merges the lane with a merge commit.

`factory land ID --approve` is the director's one-shot approval of the lane head that stopped at
merge-ready; it is refused in an unattended process, without a terminal on stdin and while autopilot
is active, and denied by the guard in a marked session. An approval counts only while autopilot is
not active, so while it runs the director approves by merging. A lane head the integration branch
already contains counts as landed externally.
"""

from __future__ import annotations

import os
import subprocess
import sys

from conftest import CLI, git
from test_authority import UNATTENDED, grant
from test_land import TIMEOUT, record
from test_land_remote import GREEN, merges, remote_land, remote_lane
from test_sticky_unattended import unattended_lane
from test_unattended_session import AUTOPILOT, HUMAN, guard, mark


def merge_ready(cli, project):
    lane = unattended_lane(cli, project)
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", *TIMEOUT, env=UNATTENDED)
    assert code == 0 and data["merge_ready"] is True, data
    return lane


def remote_ready(cli, project, tmp_path):
    """An unattended run that land --remote stopped at merge-ready with pull request 7 open."""
    def claim(lane, _bare):
        code, data, _ = cli(lane, "run", "claim", "t1", "--session", "t1", env=UNATTENDED)
        assert code == 0 and data["claim"]["unattended"] is True, data
    lane, env = remote_lane(cli, project, tmp_path, GREEN, before_finish=claim)
    code, data = remote_land(cli, lane, env, UNATTENDED)
    assert code == 0 and data["merge_ready"] is True, data
    return lane, env


def test_with_autopilot_off_the_director_approves_and_lands(cli, project, tmp_path):
    lane, env = remote_ready(cli, project, tmp_path)
    head = git(lane, "rev-parse", "HEAD")
    code, data, _ = cli(project, "land", "t1", "--approve", tty=True)
    assert code == 0 and (data["approved"], data["lane_head"]) == (True, head), data
    assert cli(lane, "run", "claim", "t1", "--session", "t2")[0] == 0
    code, data, _ = cli(lane, "land", "t1", "--session", "t2", "--remote", env=env)
    assert code == 0 and (data["landed"], data["phase"]) == (True, "done"), data
    assert len(merges(tmp_path)) == 1
    landed = [e for e in record(project, "t1")["history"] if e["event"] == "landed"][-1]
    assert landed["detail"]["approved"] is True, landed
    assert not (project / ".factory" / "autopilot" / "approvals.json").read_text().count("t1")


def test_an_approved_run_still_lands_only_through_the_pull_request(cli, project, tmp_path):
    lane, _env = remote_ready(cli, project, tmp_path)
    tip = git(project, "rev-parse", "dev")
    assert cli(project, "land", "t1", "--approve", tty=True)[0] == 0
    assert cli(lane, "run", "claim", "t1", "--session", "t2")[0] == 0
    code, data, _ = cli(lane, "land", "t1", "--session", "t2", *TIMEOUT)
    assert code == 1 and data["error"]["code"] == "remote_required", data
    assert git(project, "rev-parse", "dev") == tip


def test_with_no_remote_the_grant_does_not_offer_a_remote_only_run_again(cli, project):
    merge_ready(cli, project)
    grant(project)
    nxt = cli(project, "next", env=UNATTENDED)[1]
    assert nxt["ticket"] is None and "merge-ready" in nxt["reason"], nxt


def test_with_a_remote_a_local_merge_of_the_lane_does_not_land_it(cli, project, tmp_path):
    lane, _env = remote_ready(cli, project, tmp_path)
    git(project, "merge", "-q", "--no-ff", "-m", "director merge", "factory/t1")
    nxt = cli(project, "next", env=UNATTENDED)[1]
    assert nxt["ticket"] is None and "merge-ready" in nxt["reason"], nxt
    assert cli(lane, "run", "claim", "t1", "--session", "t2")[0] == 0
    code, data, _ = cli(lane, "land", "t1", "--session", "t2", *TIMEOUT)
    assert code == 1 and data["error"]["code"] == "remote_required", data
    assert record(project, "t1")["phase"] == "integrate"


def test_with_no_remote_an_unattended_run_cannot_be_approved(cli, project):
    merge_ready(cli, project)
    code, data, _ = cli(project, "land", "t1", "--approve", tty=True)
    assert code == 1 and data["error"]["code"] == "remote_required", data


def test_an_approval_does_not_count_while_autopilot_is_active(cli, project, tmp_path):
    lane, env = remote_ready(cli, project, tmp_path)
    assert cli(project, "land", "t1", "--approve", tty=True)[0] == 0
    nxt = cli(project, "next", env=UNATTENDED)[1]
    assert nxt["ticket"] is None and "merge-ready" in nxt["reason"], nxt
    assert cli(lane, "run", "claim", "t1", "--session", "t2", env=UNATTENDED)[0] == 0
    code, data, _ = cli(lane, "land", "t1", "--session", "t2", "--remote", env={**env, **UNATTENDED})
    assert code == 0 and (data["landed"], data.get("merge_ready")) == (False, True), data
    assert merges(tmp_path) == []


def test_no_approval_while_a_session_is_marked(cli, project):
    merge_ready(cli, project)
    mark(cli, project)
    code, data, _ = cli(project, "land", "t1", "--approve", tty=True)
    assert code == 1 and data["error"]["code"] == "autopilot_active", data


def test_another_runs_live_unattended_claim_keeps_autopilot_active(cli, project, tmp_path):
    remote_ready(cli, project, tmp_path)
    lock = project / ".factory" / "runs" / "t9.lock"
    lock.write_text('{"session": "s9", "lease_until": "2026-01-01T01:00:00Z", "unattended": true}', encoding="utf-8")
    code, data, _ = cli(project, "land", "t1", "--approve", tty=True)
    assert code == 1 and data["error"]["code"] == "autopilot_active", data
    code, data, _ = cli(project, "land", "t1", "--approve", tty=True, env={"FACTORY_NOW": "2026-01-01T02:00:00Z"})
    assert code == 0 and data["approved"] is True, data


def test_no_approval_from_below_a_claude_process_even_on_a_terminal(cli, project):
    merge_ready(cli, project)
    code, data, _ = cli(project, "land", "t1", "--approve", tty="claude")
    assert code == 1 and data["error"]["code"] == "approve_refused", data


def test_no_approval_without_a_terminal(cli, project):
    merge_ready(cli, project)
    code, data, _ = cli(project, "land", "t1", "--approve", stdin="")
    assert code == 1 and data["error"]["code"] == "approve_refused", data


def test_a_marked_session_cannot_approve_by_dropping_its_id_through_a_variable(cli, project):
    merge_ready(cli, project)
    mark(cli, project)
    env = {key: value for key, value in os.environ.items() if key != "FACTORY_UNATTENDED"}
    env.update(CLAUDE_CODE_SESSION_ID=AUTOPILOT, FACTORY=f"{sys.executable} {CLI} --project {project}")
    script = 'V=CLAUDE_CODE_SESSION; unset ${V}_ID; F=--approve; $FACTORY land t1 $F'
    proc = subprocess.run(["/bin/sh", "-c", script], cwd=project, env=env, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL)
    assert '"approved": true' not in proc.stdout, proc.stdout
    assert not (project / ".factory" / "autopilot" / "approvals.json").is_file()


def test_an_unattended_process_cannot_approve(cli, project):
    merge_ready(cli, project)
    code, data, _ = cli(project, "land", "t1", "--approve", env=UNATTENDED)
    assert code == 1 and data["error"]["code"] == "approve_refused", data


def test_only_a_merge_ready_run_can_be_approved(cli, project):
    lane = unattended_lane(cli, project)
    code, data, _ = cli(project, "land", "t1", "--approve", tty=True)
    assert code == 1 and data["error"]["code"] == "not_merge_ready", data
    assert lane.is_dir()


def test_an_approval_holds_only_for_the_lane_head_it_named(cli, project, tmp_path):
    lane, _env = remote_ready(cli, project, tmp_path)
    assert cli(project, "land", "t1", "--approve", tty=True)[0] == 0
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
