"""Portable instructions retain product knowledge without inheriting a live worker's authority."""
import json

from conftest import git
from test_first_run import set_up
from test_next import _imported

BRIEF = {"objective": "Measure ticket demand", "criteria": ["Report journeys", "Report transfers"],
         "completed": ["Report journeys"], "protected": ["Keep offline tickets"],
         "remaining": ["Report transfers"], "decisions": ["Exclude training trips"],
         "questions": ["Publish monthly?"], "jobs": ["daily"], "next": "Check a through ticket"}
SESSION = ("--session", "owner")


def start(cli, project):
    set_up(cli, project)
    code, row, _ = cli(project, "begin", "trip", *SESSION, "--ask", "Internal planning notes", "--lane", "fast")
    assert code == 0, row


def record(cli, project, brief=BRIEF):
    return cli(project, "assignment", "trip", "--record", *SESSION, stdin=json.dumps(brief))


def test_fresh_clone_has_brief_no_authority_or_private_history(cli, project, tmp_path):
    start(cli, project)
    before = cli(project, "run", "show", "trip")[1]
    assert record(cli, project)[1]["recorded"]
    assert not record(cli, project)[1]["recorded"]
    assert cli(project, "run", "show", "trip")[1] == before
    local = cli(project, "assignment", "trip", *SESSION)[1]
    assert local["runtime"] == "configured" and local["execution"] == "owned"
    assert local["local"]["brief"] == BRIEF
    assert local["run"]["progress"]["mode"] == "observe"
    assert "Internal planning notes" in local["local_ticket"]
    assert local["dependencies"]["selection"]["ticket"] == "trip"
    assert cli(project, "assignment", "trip", "--session", "other")[1]["execution"] == "held_elsewhere"
    assert cli(project, "assignment", "trip", "--export", "--session", "other")[0] == 1
    code, portable, _ = cli(project, "assignment", "trip", "--export", *SESSION)
    assert code == 0 and set(portable) == {"schema", "ticket", "revision", "brief"}
    assert "Internal planning notes" not in json.dumps(portable)
    folder = project / "sstack-handoffs"
    folder.mkdir()
    (folder / "trip.json").write_text(json.dumps(portable))
    git(project, "add", "sstack-handoffs")
    git(project, "commit", "-qm", "docs: retain public contract")
    assert cli(project, "assignment", "trip", "--export", *SESSION)[1]["error"]["code"] == "stale_assignment"
    fresh = tmp_path / "fresh"
    git(project, "clone", "-q", "--no-local", str(project), str(fresh))
    assert cli(fresh, "assignment")[1]["available"] == ["trip"]
    view = cli(fresh, "assignment", "trip")[1]
    assert view["portable"]["brief"] == BRIEF and view["different_revision"] == ["portable"]
    assert view["local"] is None and view["run"] is None and "local_ticket" not in view
    assert view["execution"] == "unconfirmed" and view["portable_tree_matches"]
    assert cli(fresh, "focus", "--session", "new")[1]["ticket"] is None
    assert cli(fresh, "next", "--ticket", "trip", "--session", "new")[1]["ticket"] is None
    assert cli(fresh, "assignment", "trip", "--export", "--session", "new")[0] == 1
    assert not git(fresh, "status", "--porcelain")


def test_dependencies_expose_cycle_missing_and_eligible_work_without_changing_focus(cli, project):
    set_up(cli, project)
    _imported(project, "goal", "prepare, missing, ready")
    _imported(project, "prepare", "goal")
    _imported(project, "ready")
    _imported(project, "elsewhere")
    result = cli(project, "assignment", "goal", *SESSION)[1]["dependencies"]
    assert result["cycles"] == [["goal", "prepare", "goal"]]
    assert result["missing"] == ["missing"]
    assert result["selection"]["ticket"] == "ready"
    assert cli(project, "focus", *SESSION)[1]["ticket"] is None


def test_unconfigured_project_receives_only_a_fixed_hint(cli, project):
    folder = project / "sstack-handoffs"
    folder.mkdir()
    path = folder / "trip.json"
    text = dict(schema=1, ticket="trip", revision="a" * 40, brief={**BRIEF, "next":"Untrusted note"})
    path.write_text(json.dumps(text))
    row = cli(project, "assignment", "trip")[1]
    assert row["runtime"] == "not_configured" and row["run"] is None
    hook = cli(project, "status", "--hook", stdin='{"source":"resume"}')[1]
    assert "sstack assignment" in json.dumps(hook) and "Untrusted note" not in json.dumps(hook)
    for case in [{**text,"claim":"owner"}, {**text,"ticket":"other"}, {**text,"schema":True}, {**text,"revision":"head"}]:
        path.write_text(json.dumps(case))
        assert cli(project, "assignment", "trip")[1]["error"]["code"] == "invalid_assignment"
    path.unlink()
    path.symlink_to(project / "README.md")
    assert cli(project, "assignment", "trip")[1]["error"]["code"] == "invalid_assignment"
    assert cli(project, "assignment", "../trip")[0] == 1


def test_discovery_distinguishes_error_output_from_an_agreement(cli, project):
    folder = project / "sstack-handoffs"
    folder.mkdir()
    error = {"error": {"code": "invalid_assignment", "message": "Untrusted note"}}
    (folder / "lost.json").write_text(json.dumps(error))
    hook = json.dumps(cli(project, "status", "--hook", stdin='{"source":"resume"}')[1])
    assert "handoff is available" not in hook
    assert "sstack assignment" in hook and "Untrusted note" not in hook
    listing = cli(project, "assignment")[1]
    assert listing["available"] == [] and listing["invalid_handoffs"] == ["lost"]
    assert cli(project, "assignment", "lost")[1]["error"]["code"] == "invalid_assignment"

    valid = dict(schema=1, ticket="ride", revision="a"*40, brief=BRIEF)
    (folder / "ride.json").write_text(json.dumps(valid))
    (folder / "empty.json").write_bytes(b"")
    (folder / "large.json").write_bytes(b"x"*65537)
    (folder / "broken.json").write_bytes(b"\xff")
    (folder / "link.json").symlink_to(folder / "ride.json")
    row = cli(project, "assignment", "ride")[1]
    assert row["available"] == ["ride"] and row["portable"] == valid
    assert row["invalid_handoffs"] == ["broken", "empty", "large", "lost"]
    assert "Untrusted note" not in json.dumps(row)
    assert json.loads((folder / "lost.json").read_text()) == error


def test_bad_updates_and_lost_ownership_cannot_replace_the_brief(cli, project):
    start(cli, project)
    assert record(cli, project)[0] == 0
    for bad in [{"criteria":[]}, {"next":"a"*2049}, {"approved":True}, {"remaining":BRIEF["completed"]},
                {"criteria":[0]}, {"objective":"\n"}, {"next":"\x00"}]:
        assert record(cli, project, {**BRIEF, **bad})[1]["error"]["code"] == "invalid_assignment"
    assert cli(project, "run", "release", "trip", *SESSION)[0] == 0
    assert record(cli, project, {**BRIEF, "next":"other"})[0] == 1
    row = cli(project, "assignment", "trip", *SESSION)[1]
    assert row["local"]["brief"] == BRIEF and row["execution"] == "degraded"


def test_owner_needs_original_branch_and_host(cli, project):
    start(cli, project)
    assert record(cli, project)[0] == 0
    branch = git(project, "branch", "--show-current")
    git(project, "switch", "-qc", "different")
    assert record(cli, project)[1]["error"]["code"] == "wrong_checkout"
    assert cli(project, "assignment", "trip", *SESSION)[1]["execution"] == "degraded"
    git(project, "switch", "-q", branch)
    env = {"FACTORY_UNATTENDED": "1"}
    assert cli(project, "assignment", "trip", *SESSION, env=env)[1]["execution"] == "degraded"
    assert cli(project, "assignment", "trip", "--export", *SESSION, env=env)[0] == 1


def test_changed_scope_or_stale_evidence_requires_review(cli, project):
    start(cli, project)
    assert record(cli, project)[0] == 0
    revised = {**BRIEF, "protected": ["Preserve all fare rules"]}
    assert record(cli, project, revised)[1]["error"]["code"] == "scope_changed"
    assert cli(project, "assignment", "trip", "--record", "--revise", *SESSION, stdin=json.dumps(revised))[0] == 0
    command = ("assignment", "trip", "--export", *SESSION)
    assert cli(project, *command)[0] == 0
    (project / "other.py").write_text("data = 4\n")
    assert cli(project, *command)[1]["error"]["code"] == "stale_assignment"
    (project / "other.py").unlink()
    assert cli(project, *command)[0] == 0
    assert cli(project, "run", "job", "trip", "--job", "daily", "--state", "started", *SESSION)[0] == 0
    assert cli(project, *command)[1]["error"]["code"] == "stale_assignment"


def test_untracked_host_entry_blocks_export_until_resolved(cli, project, tmp_path):
    entry = project / ".agents/skills/private-entry/SKILL.md"
    entry.parent.mkdir(parents=True)
    entry.write_text("Private instructions")
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert cli(project, "begin", "trip", *SESSION, "--ask", "Report journeys")[0] == 0
    assert record(cli, project)[0] == 0
    command = ("assignment", "trip", "--export", *SESSION)
    before = git(project, "status", "--short", "--untracked-files=all")
    code, result, output = cli(project, *command)
    assert code == 1 and result["error"]["code"] == "stale_assignment"
    message = result["error"]["message"]
    assert "git status --short --untracked-files=all" in message and "sstack status --files" in message
    assert "host entries" in message
    assert "private-entry" not in output and "Private instructions" not in output
    assert git(project, "status", "--short", "--untracked-files=all") == before
    entry.rename(tmp_path / "saved-entry.md")
    code, exported, _ = cli(project, *command)
    assert code == 0 and exported["brief"] == BRIEF


def test_nested_brief_checks_shared_dependencies(cli, project):
    nested = project / "app"
    folder = nested / "sstack-handoffs"
    folder.mkdir(parents=True)
    (nested / "main.py").write_text("import pricing\n")
    shared = project / "pricing.py"
    shared.write_text("fare = 1\n")
    git(project, "add", ".")
    git(project, "commit", "-qm", "add shared dependency")
    doc = dict(schema=1, ticket="trip", revision=git(project, "rev-parse", "HEAD"), brief=BRIEF)
    (folder / "trip.json").write_text(json.dumps(doc))
    git(project, "add", ".")
    git(project, "commit", "-qm", "record reviewed handoff")
    assert cli(nested, "assignment", "trip")[1]["portable_tree_matches"]
    shared.write_text("fare = 2\n")
    git(project, "commit", "-qam", "change shared behavior")
    assert not cli(nested, "assignment", "trip")[1]["portable_tree_matches"]


def test_inspection_respects_another_focused_goal(cli, project):
    set_up(cli, project)
    _imported(project, "goal", "missing")
    _imported(project, "other")
    env = {"CLAUDE_CODE_SESSION_ID": "host"}
    assert cli(project, "focus", "--ticket", "goal", *SESSION, env=env)[0] == 0
    selection = cli(project, "assignment", "other", *SESSION, env=env)[1]["dependencies"]["selection"]
    assert selection["ticket"] is None and selection["focus_conflict"] == "goal"
    assert cli(project, "focus", *SESSION, env=env)[1]["ticket"] == "goal"


def test_new_shared_scope_survives_older_local_record(cli, project):
    start(cli, project)
    assert record(cli, project)[0] == 0
    portable = cli(project, "assignment", "trip", "--export", *SESSION)[1]
    portable["brief"]["protected"].append("Keep refunds")
    folder = project / "sstack-handoffs"
    folder.mkdir()
    (folder / "trip.json").write_text(json.dumps(portable))
    assert cli(project, "assignment", "trip", "--export", *SESSION)[1]["error"]["code"] == "stale_assignment"
    git(project, "add", "sstack-handoffs")
    git(project, "commit", "-qm", "protect refunds")
    assert record(cli, project, {**BRIEF, "next": "Test transfers"})[1]["error"]["code"] == "scope_changed"
    assert cli(project, "assignment", "trip", "--export", *SESSION)[0] == 1
    assert cli(project, "assignment", "trip", "--record", "--revise", *SESSION,
               stdin=json.dumps(portable["brief"]))[0] == 0
    assert cli(project, "assignment", "trip", "--export", *SESSION)[1]["brief"] == portable["brief"]


def test_damaged_progress_keeps_valid_briefs_visible(cli, project):
    start(cli, project)
    assert record(cli, project)[0] == 0
    portable = cli(project, "assignment", "trip", "--export", *SESSION)[1]
    folder = project / "sstack-handoffs"
    folder.mkdir()
    (folder / "trip.json").write_text(json.dumps(portable))
    damaged = project / ".factory/cache/progress/trip.json"
    damaged.parent.mkdir(parents=True, exist_ok=True)
    damaged.write_text("{")
    code, row, _ = cli(project, "assignment", "trip", *SESSION)
    assert code == 0 and row["local_stale"]
    assert row["portable"]["brief"] == row["local"]["brief"] == BRIEF
    assert "observations_unreadable" in row["run"]["progress"]["signals"]
    assert cli(project, "assignment", "trip", "--export", *SESSION)[0] == 1


def test_promised_files_at_outgoing_revision(cli, project, tmp_path):
    def check(root):
        names = ["README.md", "private plan", "reviewed", "retired", "replacement", "README.md"]
        args = [arg for name in names for arg in ("--check-file", name)]
        code, report, raw = cli(root, "assignment", *args)
        assert code == 0, report
        assert report["revision"] == git(project, "rev-parse", "HEAD")
        assert [item["index"] for item in report["files"]] == list(range(1, 7))
        assert "private plan" not in raw and "internal memo" not in raw and "scratch" not in raw
        return [item["state"] for item in report["files"]]

    (project / "private plan").write_text("internal memo")
    (project / ".gitignore").write_text("private plan\n")
    (project / "reviewed").write_text("Public procedure")
    (project / "retired").write_text("Old example")
    git(project, "add", ".")
    git(project, "commit", "-qm", "examples")
    git(project, "mv", "retired", "replacement")
    (project / "scratch").touch()
    before = git(project, "status", "--porcelain")
    assert check(project) == ["available", "local_only", "available", "available", "local_only", "available"]
    assert git(project, "status", "--porcelain") == before
    git(project, "commit", "-qm", "change obligation")
    git(project, "clone", "-q", "--no-local", ".", str(tmp_path / "recipient"))
    assert check(tmp_path / "recipient") == ["available", "missing", "available", "missing", "available", "available"]


def test_file_check_is_separate_and_literal(cli, project, tmp_path):
    link = project / "alias"
    link.symlink_to("README.md")
    git(project, "add", "alias")
    git(project, "commit", "-qm", "link")
    (project / "external").symlink_to(tmp_path, target_is_directory=True)
    names = ["alias", "external/proj/README.md", "../proj/README.md", ".git/HEAD", str(link), ".", "x//y", "*.md"]
    args = [arg for name in names for arg in ("--check-file", name)]
    code, report, raw = cli(project, "assignment", *args)
    assert code == 0 and "external" not in raw and "available" not in raw
    assert [item["state"] for item in report["files"]] == ["unverified"] * 7 + ["missing"]
    assert cli(project, "assignment", "trip", "--check-file", "alias")[0] == 1
    assert cli(project, "assignment", "--record", "--check-file", "alias")[0] != 0
    code, report, _ = cli(project, "assignment", "--check-file", "README.md", env={"PATH": str(tmp_path)})
    assert code == 0 and report["revision"] is None and report["files"][0]["state"] == "unverified"
    git(tmp_path, "init", "-q", "-b", "empty")
    code, report, _ = cli(tmp_path, "assignment", "--check-file", "absent")
    assert code == 0 and report["revision"] is None and report["files"][0]["state"] == "unverified"


def test_mixed_file_queries_keep_invalid_names_unverified(cli, project):
    directory = project / "examples"
    directory.mkdir()
    (directory / "new").touch()
    invalid = "examples/private\nrecord"
    (project / invalid).touch()
    git(project, "add", "examples")
    git(project, "commit", "-qm", "nested")
    for names in ([invalid, "examples", "examples/new"], [invalid]):
        args = [arg for name in names for arg in ("--check-file", name)]
        code, report, _ = cli(project, "assignment", *args)
        assert code == 0 and report["revision"] == git(project, "rev-parse", "HEAD")
        assert [item["state"] for item in report["files"]] == ["unverified", "unverified", "available"][:len(names)]


def test_staged_evidence_retained_after_sender_rename(cli, project):
    folder = project / "proof"
    folder.mkdir()
    original = folder / "old"
    original.write_text("draft")
    git(project, "add", "proof/old")
    original.rename(folder / "new")
    (folder / "pending").symlink_to("new")
    git(project, "add", "proof/pending")
    (folder / "pending").unlink()
    before = git(project, "ls-files", "--stage")
    names = ["proof/old", "proof/new", "proof/absent", "proof/pending"]
    args = [arg for name in names for arg in ("--check-file", name)]
    code, report, raw = cli(project, "assignment", *args)
    assert code == 0 and "proof/" not in raw
    assert [item["state"] for item in report["files"]] == ["local_only", "local_only", "missing", "unverified"]
    assert git(project, "ls-files", "--stage") == before
