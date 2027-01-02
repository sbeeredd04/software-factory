"""A refused checkout can be handed off without replaying a private ask or undoing a restriction."""

import shlex

import pytest

from conftest import git
from test_first_run import change_and_finish, repository, set_up
from test_queue import ticket
from test_work_status import snapshot


def retry(message):
    return shlex.split(message[message.index("factory begin "):])[1:]


def restrict(project):
    (project / ".factory/authority.toml").write_text("[authority]\nstatus_writeback = false\n")
    git(project, "add", "-f", ".factory/authority.toml")
    git(project, "commit", "-qm", "Restrict write-back")
    return git(project, "rev-parse", "HEAD")


@pytest.mark.parametrize("explicit", [False, True])
def test_start_from_saved_request_after_a_base_change(cli, tmp_path, explicit):
    project = repository(tmp_path / "desk", "main")
    set_up(cli, project)
    assert cli(project, "begin", "t1", "--session", "s", "--ask", "Fix greeting.")[0] == 0
    assert change_and_finish(cli, project)["phase"] == "done"
    old = git(project, "rev-parse", "HEAD")
    head = restrict(project)
    start = ("begin", "print", "--session", "evening")
    branch = "proof" if explicit else "factory/print"
    args = (*start, "--ask", "Private request.", "--after", "t1", "--lane", "high")
    if explicit:
        args += ("--branch", branch, "--base-sha", old[:12])
    code, data, _ = cli(project, *args)
    assert code == 1 and data["error"]["code"] == "base_config_changed", data
    message = data["error"]["message"]
    assert cli(project, *args)[1]["error"]["code"] == "invalid_after"
    assert cli(project, "ticket", "show", "print")[1]["after"] == ["t1"]
    assert not git(project, "branch", "--list", branch)
    assert "Private request" not in message and "status_writeback" not in message
    assert head in message and old in message
    assert "factory ticket show print" in message and "saved" in message
    command = retry(message)
    assert command == [*start, "--lane", "high", "--branch", branch, "--base-sha", "REVIEWED_SHA"]

    # Once the successor of the verified commit is reviewed, keep the saved request and prerequisites.
    command[-1] = head
    code, started, _ = cli(project, *command)
    assert code == 0 and started["created_run"] and not started["created_ticket"]
    assert started["lane"] == "high" and started["base_sha"] == head and started["branch"] == branch
    assert git(project, "rev-parse", "factory/t1") == head
    assert not cli(project, "authority", "check", "status-writeback")[1]["allowed"]


def test_resume_identifies_the_run_and_both_commits_before_reconciliation(cli, project):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    grants = project / ".factory/authority.toml"
    grants.write_text("[authority]\nstatus_writeback = true\n")
    git(project, "add", "-f", ".factory/authority.toml")
    git(project, "commit", "-qm", "Allow write-back")
    assert cli(project, "begin", "map", "--branch", "route", "--session", "day", "--ask", "Private map.")[0] == 0
    (project / "map.py").write_text("origin = 0\n")
    git(project, "add", "map.py")
    git(project, "commit", "-qm", "Draft map")
    old = git(project, "rev-parse", "HEAD")
    assert cli(project, "run", "release", "map", "--session", "day")[0] == 0
    git(project, "switch", "-q", "main")
    head = restrict(project)
    before = snapshot(project)
    start = ("begin", "map", "--session", "night shift", "--lane", "high")
    code, data, _ = cli(project, *start)
    assert code == 1 and data["error"]["code"] == "base_config_changed"
    message = data["error"]["message"]
    assert snapshot(project) == before
    assert head in message and old in message and "route" in message
    assert retry(message) == list(start)
    assert "Private map" not in message and "status_writeback" not in message

    # The operator aligns the run branch with the restriction. No new run or branch is needed.
    git(project, "switch", "-q", "route")
    git(project, "restore", "--source", head, "--", ".factory/authority.toml")
    git(project, "commit", "-qam", "Carry the decision")
    git(project, "switch", "-q", "main")
    code, resumed, _ = cli(project, *retry(message))
    assert code == 0 and not resumed["created_run"] and resumed["lane"] == "high"
    assert resumed["branch"] == "route" and (project / "map.py").is_file()
    assert not cli(project, "authority", "check", "status-writeback")[1]["allowed"]


@pytest.mark.parametrize("pinned", [False, True])
def test_imported_ticket_keeps_the_callers_high_lane_on_retry(cli, project, pinned):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    ticket(project, "labels", "Labels", "Private label instructions.")
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "Queue labels")
    git(project, "branch", "typeset")
    head = restrict(project)
    assert cli(project, "queue", "sync")[0] == 0
    args = ("begin", "labels", "--session", "shift", "--lane", "high", "--branch", "typeset")
    if pinned:
        args += ("--base-sha", git(project, "rev-parse", "typeset"))
    saved = project / ".factory/tickets/labels/ticket.md"
    before = saved.read_bytes()
    code, data, _ = cli(project, *args)
    assert code == 1 and data["error"]["code"] == "base_config_changed"
    assert saved.read_bytes() == before and git(project, "rev-parse", "HEAD") == head
    assert not (project / ".factory/runs/labels.json").exists()
    message = data["error"]["message"]
    assert "Private label" not in message
    assert "reviewed tip" in message
    command = retry(message)
    assert command == (list(args[:-1]) + ["REVIEWED_SHA"] if pinned else list(args))

    git(project, "switch", "-q", "typeset")
    git(project, "restore", "--source", head, "--", ".factory/authority.toml")
    git(project, "add", "-f", ".factory/authority.toml")
    git(project, "commit", "-qm", "Preserve the restriction")
    git(project, "switch", "-q", "main")
    reviewed = git(project, "rev-parse", "typeset")
    if pinned:
        command[-1] = reviewed
    code, started, _ = cli(project, *command)
    assert started.get("base_sha") == reviewed, started
    assert code == 0 and started["lane"] == "high" and not started["created_ticket"]
    assert not cli(project, "authority", "check", "status-writeback")[1]["allowed"]


def test_new_worker_cannot_drop_an_existing_branch_and_high_review(cli, project):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    ticket(project, "banner", "Banner", "Private spacing change.")
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "Import banner")
    git(project, "switch", "-qc", "layout/long")
    (project / "base.txt").write_text("Use this layout.\n")
    git(project, "add", "base.txt")
    git(project, "commit", "-qm", "Prepare the requested layout")
    old = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", "main")
    head = restrict(project)
    git(project, "branch", "unrelated")
    assert cli(project, "queue", "sync")[0] == 0
    args = ("begin", "banner", "--session", "sender", "--lane", "high", "--branch", "layout/long")
    assert cli(project, *args)[1]["error"]["code"] == "base_config_changed"
    # Local acceptance notes can be added without changing the imported request.
    with (project / ".factory/tickets/banner/ticket.md").open("a") as f:
        f.write("\n## Acceptance\nUse the prepared layout.\n")
    before = snapshot(project)
    scoped = ("--ticket", "banner", "--session", "different")
    views = (cli(project, "next", *scoped)[1], cli(project, "status", "--work", *scoped)[1],
             cli(project, "assignment", "banner", "--session", "different")[1]["dependencies"]["selection"])
    for view in views:
        action = view.get("action") or view["reason"]
        assert "layout/long" in action and "high" in action and "Private" not in action
    assert snapshot(project) == before
    retry_args = ("begin", "banner", "--session", "different")
    for options in ((), ("--branch", "unrelated", "--lane", "fast")):
        assert cli(project, *retry_args, *options)[1]["error"]["code"] == "invalid_branch"
    assert git(project, "rev-parse", "HEAD") == head
    git(project, "switch", "-q", "layout/long")
    git(project, "restore", "--source", head, "--", ".factory/authority.toml")
    git(project, "add", "-f", ".factory/authority.toml")
    git(project, "commit", "-qm", "Retain current restrictions")
    tip = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", "main")
    correct = (*retry_args, "--branch", "layout/long")
    assert cli(project, *correct, "--base-sha", old)[1]["error"]["code"] == "branch_base_mismatch"
    code, data, _ = cli(project, *correct, "--lane", "fast")
    assert code == 0 and data["branch"] == "layout/long" and data["base_sha"] == tip
    assert data["approval_required"] and data["phase"] == "plan" and data["lane"] == "high"
    assert "previous start" in data["lane_reason"]
    assert (project / "base.txt").is_file()
    assert not cli(project, "authority", "check", "status-writeback")[1]["allowed"]


@pytest.mark.parametrize("replaced", [False, True])
def test_destination_belongs_to_the_request_and_tracks_reviewed_changes(cli, project, replaced):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    ticket(project, "pages", "Brochure", "Print on both sides.")
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "Share an assignment")
    old = git(project, "rev-parse", "HEAD")
    for branch in ("layout", "colour"):
        git(project, "branch", branch)
    head = restrict(project)
    git(project, "branch", "approved")
    assert cli(project, "queue", "sync")[0] == 0
    start = ("begin", "pages", "--session", "first", "--branch", "layout", "--lane", "high")
    assert cli(project, *start)[1]["error"]["code"] == "base_config_changed"
    later = ("begin", "pages", "--session", "second")
    if replaced:
        ticket(project, "pages", "Summary", "Print on one side.")
        assert cli(project, "queue", "sync")[0] == 0
        assert "layout" not in cli(project, "next", "--ticket", "pages")[1]["reason"]
        code, made, _ = cli(project, *later, "--lane", "fast")
        assert code == 0 and made["lane"] == "fast" and made["branch"] != "layout"
        return
    code, fresh, _ = cli(project, *later, "--branch", "new-proof", "--base-sha", old, "--lane", "fast")
    assert code == 1 and fresh["error"]["code"] == "base_config_changed"
    assert "--lane high" in fresh["error"]["message"] and "--lane fast" not in fresh["error"]["message"]
    assert not git(project, "branch", "--list", "new-proof")
    code, refused, _ = cli(project, *later, "--branch", "colour", "--base-sha", old, "--lane", "fast")
    assert code == 1 and refused["error"]["code"] == "base_config_changed"
    assert "--lane high" in refused["error"]["message"] and "--lane fast" not in refused["error"]["message"]
    assert "--branch colour" in cli(project, "next", "--ticket", "pages")[1]["reason"]
    code, made, _ = cli(project, *later, "--branch", "approved", "--base-sha", head)
    assert code == 0 and made["replaced_branch"] == "colour" and made["approval_required"]
    assert not (project / ".factory/runs/pages.retry").exists()


@pytest.mark.parametrize("change", ["unchanged", "notes", "heading", "spaced", "new"])
def test_direct_checkout_tracks_the_request_and_allows_acceptance_notes(cli, project, change):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    git(project, "switch", "-qc", "print/leaflet")
    (project / "trim.txt").write_text("6mm\n")
    git(project, "add", "trim.txt")
    git(project, "commit", "-qm", "Prepare the requested format")
    git(project, "switch", "-q", "main")
    head = restrict(project)
    code, failure, _ = cli(project, "begin", "batch", "--branch", "print/leaflet", "--lane", "high",
                           "--session", "first", "--ask", "Use the approved trim.\n\n## Output\nTwo copies.")
    assert code == 1 and failure["error"]["code"] == "base_config_changed"
    saved = project / ".factory/tickets/batch/ticket.md"
    if change != "unchanged":
        text = saved.read_text()
        if change == "new":
            text = text.replace("Use the approved trim.", "Choose a new size.").replace("lane: high", "lane: fast")
        gap = {"heading": "", "spaced": "\n  \n\n"}.get(change, "\n")
        saved.write_text(text + gap + "## Details\nKeep the bleed.\n\n## Acceptance\nCheck both sides.\n")
    choice = cli(project, "status", "--work", "--ticket", "batch", "--session", "later")[1]
    code, result, _ = cli(project, "begin", "batch", "--session", "later", "--lane", "fast")
    if change == "new":
        assert choice["blocker"] is None
        assert code == 0 and result["branch"] == "factory/batch" and result["lane"] == "fast"
        return
    assert code == 1 and result["error"]["code"] == "invalid_branch", result
    assert "--branch print/leaflet" in choice["action"] and "--lane high" in choice["action"]
    assert git(project, "rev-parse", "HEAD") == head
    assert not (project / ".factory/runs/batch.json").exists()


@pytest.mark.parametrize(("frozen", "broad"), [((), "bill"), (("art", "wrap"), "wrap")])
def test_pending_checkout_yields_to_ready_work_within_scope(cli, project, frozen, broad):
    from test_next import freeze

    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    ticket(project, "art", "Art", "Private artwork.")
    ticket(project, "bill", "Invoice", "Print a receipt.")
    ticket(project, "wrap", "Wrapper", "Protect the item.")
    ticket(project, "ship", "Delivery", "Dispatch a parcel.", "after: [art, wrap]\n")
    ticket(project, "poster", "Poster", "Print large signs.", "after: [art]\n")
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "Record the requests")
    git(project, "branch", "proof/canvas")
    head = restrict(project)
    assert cli(project, "queue", "sync")[0] == 0
    for key in frozen:
        freeze(project, cli, key)
    start = ("begin", "art", "--session", "day", "--branch", "proof/canvas", "--lane", "high")
    assert cli(project, *start)[1]["error"]["code"] == "base_config_changed"
    before = snapshot(project)
    for goal, expected in ((None, broad), ("ship", "wrap"), ("poster", "art"), ("art", "art")):
        args = ("--session", "late") + (("--ticket", goal) if goal else ())
        choice = cli(project, "next", *args)[1]
        view = cli(project, "status", "--work", *args)[1]
        assert choice["ticket"] == view["selection"]["ticket"] == expected
        if expected == "art":
            assert choice["checkout_blocker"] == view["blocker"] == "invalid_branch"
            assert "proof/canvas" in choice["reason"] and "--lane high" in view["action"]
        else:
            assert not view["blocker"] and "proof/canvas" not in str([choice, view])
        assert "Private artwork" not in str([choice, view])
    assert snapshot(project) == before
    assert cli(project, "begin", "art", "--session", "late")[1]["error"]["code"] == "invalid_branch"
    code, work, _ = cli(project, "begin", "wrap", "--session", "late")
    assert code == 0 and work["base_sha"] == head and work["branch"] == "factory/wrap"


def test_new_replacement_branch_requires_a_full_commit_id(cli, project):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    git(project, "branch", "original")
    head = restrict(project)
    start = ("begin", "poster", "--session", "first", "--branch", "original", "--lane", "high")
    assert cli(project, *start, "--ask", "Prepare a poster.")[1]["error"]["code"] == "base_config_changed"
    # Git accepts an annotated tag object as a start point, but checks out a different object.
    git(project, "tag", "-a", "draft", "-m", "Draft")
    replacement = ("begin", "poster", "--session", "second", "--branch", "revised", "--lane", "fast")
    before = snapshot(project)
    for wrong in (git(project, "rev-parse", "draft"), "f" * len(head)):
        code, data, _ = cli(project, *replacement, "--base-sha", wrong)
        assert code == 1 and data["error"]["code"] == "invalid_base", data
        assert snapshot(project) == before
    code, made, _ = cli(project, *replacement, "--base-sha", head)
    assert code == 0 and made["replaced_branch"] == "original" and made["approval_required"]
    assert made["branch"] == "revised" and made["base_sha"] == git(project, "rev-parse", "HEAD") == head


def test_retry_instruction_reflects_the_tickets_required_review(cli, project):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    ticket(project, "poster", "Poster", "Prepare a proof.", "review: high\n")
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "Queue print work")
    git(project, "branch", "print/ready")
    restrict(project)
    assert cli(project, "queue", "sync")[0] == 0
    code, result, _ = cli(project, "begin", "poster", "--session", "day", "--branch", "print/ready", "--lane", "fast")
    assert code == 1 and result["error"]["code"] == "base_config_changed"
    instruction = retry(result["error"]["message"])
    assert instruction[instruction.index("--lane") + 1] == "high"
    view = cli(project, "status", "--work", "--ticket", "poster", "--session", "night")[1]
    assert "--lane high" in view["action"] and "--lane fast" not in view["action"]
