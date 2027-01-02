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


def test_deferred_findings_do_not_erase_the_work_handoff(cli, project, monkeypatch):
    from conftest import PLUGIN
    from factory_cli import progress
    from factory_cli.common import Context

    start(cli, project)
    before = cli(project, "run", "show", "trip")[1]
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    monkeypatch.delenv("FACTORY_UNATTENDED", raising=False)
    ctx = Context(project=project, plugin_root=PLUGIN)
    finding = {"criterion": "Report transfers", "outcome": "stalled", "evidence": "Missing connection",
               "change": "Still unexplained", "next": "Compare the two station identifiers"}

    def add(**fields):
        return progress.record(ctx, "trip", "owner", {**finding, **fields})

    def distract():
        for i in range(progress.LIMIT + 3):
            add(outcome="deferred", evidence=f"Typo on unrelated page {i}")

    add()
    last = add(evidence="Missing connection after rebuilding the index")["latest"]
    assert record(cli, project)[1]["recorded"]
    distract()
    view = cli(project, "assignment", "trip", *SESSION)[1]
    work = view["run"]["progress"]
    assert work["latest"] == last
    assert work["signals"] == ["stalled", "side_investigations"]
    assert work["count"] == progress.LIMIT and work["deferred_count"] == progress.LIMIT - 2
    assert work["latest_deferred"]["evidence"] == f"Typo on unrelated page {progress.LIMIT + 2}"
    assert view["local_stale"] and view["local"]["brief"] == BRIEF
    corrected = add(outcome="refuted", evidence="Both stations match", change="Station IDs ruled out",
                    next="Check service dates")["latest"]
    distract()
    after = cli(project, "progress", "trip")[1]
    assert after["latest"] == corrected and after["signals"] == ["side_investigations"]
    assert cli(project, "run", "show", "trip")[1] == before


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


def test_uncommitted_intent_distinguishes_local_review_from_portable_tree(cli, project):
    start(cli, project)
    assert cli(project, "intent", "render")[0] == 0
    git(project, "add", ".factory/tickets/trip/ticket.md", ".factory/intent/INTENT.md")
    git(project, "commit", "-qm", "docs: baseline ticket and intent")
    command = ("assignment", "trip", *SESSION)
    assert record(cli, project)[1]["recorded"]
    portable = cli(project, *command, "--export")[1]
    handoff = project / "sstack-handoffs/trip.json"
    handoff.parent.mkdir()
    handoff.write_text(json.dumps(portable))
    git(project, "add", "sstack-handoffs/trip.json")
    git(project, "commit", "-qm", "docs: save reviewed brief")
    head = git(project, "rev-parse", "HEAD")
    assert record(cli, project)[1]["recorded"]
    assert not git(project, "status", "--porcelain")
    before = cli(project, *command)[1]
    assert not before["local_stale"] and before["portable_tree_matches"]

    decision = "Count each transfer once"
    assert cli(project, "intent", "append", "--type", "decision", "--text", decision)[0] == 0
    for staged in (False, True):
        if staged:
            git(project, "add", "-u", ".factory/intent")
        view = cli(project, *command)[1]
        assert view["revision"] == head and view["local_stale"]
        code, error, _ = cli(project, *command, "--export")
        assert code == 1 and error["error"]["code"] == "stale_assignment"
        assert view["portable_tree_matches"] is False

    revised = dict(BRIEF, decisions=[*BRIEF["decisions"], decision])
    assert record(cli, project, revised)[1]["recorded"]
    after = cli(project, *command)[1]
    assert after["runtime"] == "configured" and after["execution"] == "owned"
    assert not after["local_stale"] and after["portable_tree_matches"] is False
    assert after["portable"] == portable and git(project, "rev-parse", "HEAD") == head
    code, exported, _ = cli(project, *command, "--export")
    assert code == 0 and exported == dict(schema=1, ticket="trip", revision=head, brief=revised)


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
    # A parent module can be imported under a different Python version than the CLI.
    import py_compile
    cache = project / "__pycache__"
    cache.mkdir(exist_ok=True)
    py_compile.compile(str(shared), cfile=str(cache / "pricing.cpython-310.pyc"), doraise=True)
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


def test_handoff_warns_locally_about_omitted_jobs_without_exporting_them(cli, project, monkeypatch, capsys):
    from factory_cli.cli import main

    start(cli, project)
    job = ("run", "job", "trip", *SESSION, "--job", "private-replay", "--state")
    assert cli(project, *job, "started")[0] == 0
    amended = {**BRIEF, "jobs": ["private-replay-2"]}
    code, row, raw = record(cli, project, amended)
    assert code == 0 and row["unlisted_jobs"] == 1 and "private-replay" not in raw
    assert "sstack assignment trip" in row["notice"]
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")
    export = ["--project", str(project), "assignment", "trip", "--export", *SESSION]
    assert main(export) == 0
    printed = capsys.readouterr()
    assert row["notice"] in printed.err and "private-replay" not in printed.err
    portable = json.loads(printed.out)
    assert portable["brief"] == amended and set(portable) == {"schema", "ticket", "revision", "brief"}
    assert cli(project, *job, "finished", "--exit-code", "0")[0] == 0
    assert cli(project, *export[2:])[1]["error"]["code"] == "stale_assignment"
    assert "unlisted_jobs" not in record(cli, project, amended)[1]
    assert main(export) == 0 and not capsys.readouterr().err


def test_file_checks_batch_unrelated_paths_but_keep_requested_parents_separate(project):
    from unittest.mock import patch

    from conftest import PLUGIN
    from factory_cli import assignment
    from factory_cli.common import Context

    ctx = Context(project, PLUGIN)
    names = ["README.md", "manual/draft", "data/export/staged", "README.md"]
    staged = project / names[2]
    staged.parent.mkdir(parents=True)
    staged.touch()
    git(project, "add", names[2])
    staged.unlink()
    with patch.object(assignment, "_file_states", wraps=assignment._file_states) as batches:
        report = assignment._check_files(ctx, names)
        assert [row["state"] for row in report["files"]] == ["available", "missing", "local_only", "available"]
        batches.assert_called_once_with(project, report["revision"], set(names))
        batches.reset_mock()
        report = assignment._check_files(ctx, ["data", "data.csv", names[2]])
        assert [row["state"] for row in report["files"]] == ["unverified", "missing", "local_only"]
        assert all(not {"data", names[2]} <= call.args[2] for call in batches.call_args_list)
        batches.side_effect = [OSError("argument list too long"), {"README.md": "available"}, {names[1]: "missing"}]
        retried = assignment._check_files(ctx, names[:2])
        assert retried["files"] == [{"index": 1, "state": "available"}, {"index": 2, "state": "missing"}]


def test_owner_can_find_changed_ruling_after_a_branch_and_worker_switch(cli, project):
    start(cli, project)
    old = "Transfers expire at midnight"
    new = "Transfers expire two hours after validation"
    append = ("intent", "append", "--type", "decision", "--text")
    assert cli(project, *append, "Keep station numbers")[0] == 0
    assert cli(project, "assume", "trip", *SESSION, "--text", "No transfer expiry (guess)")[0] == 0
    assert cli(project, "strike", "trip", "1", *SESSION, stdin=old)[0] == 0
    (project / "transfer.py").write_text("def expiry(hour):\n    return 24\n")
    (project / "test_transfer.py").write_text("from transfer import expiry\n\ndef test_expiry():\n    assert expiry(22) == 24\n")
    git(project, "add", "transfer.py", "test_transfer.py", ".factory/tickets", ".factory/intent")
    git(project, "commit", "-qm", "test: check transfers")
    assert cli(project, "verify", "trip", *SESSION)[1]["verdict"] == "pass"
    observation = {"criterion": "Check transfers", "outcome": "observed", "evidence": "Private sample",
                   "change": "Checked expiry", "next": old}
    assert cli(project, "progress", "trip", "--record", *SESSION, stdin=json.dumps(observation))[0] == 0
    assert cli(project, "run", "release", "trip", *SESSION)[0] == 0
    git(project, "switch", "main")
    source = cli(project, *append, old)[1]["id"]
    first = cli(project, *append, "Transfers expire after two stops", "--supersedes", source)[1]["id"]
    replacement = cli(project, *append, new, "--supersedes", first)[1]["id"]
    other = cli(project, *append, "No bicycles")[1]["id"]
    assert cli(project, *append, "Allow bicycles", "--supersedes", other)[0] == 0
    assert cli(project, *append, "Keep the old rule", "--supersedes", replacement, "--pending")[0] == 0
    owner = ("--session", "returning")
    assert cli(project, "begin", "trip", *owner)[0] == 0
    active = cli(project, "intent", "show")[1]["active"]
    current = next(e["id"] for e in active if e["text"] == new)
    assert current != replacement
    assert cli(project, "assignment", "trip", "--record", *owner, stdin=json.dumps(BRIEF))[0] == 0
    view = cli(project, "assignment", "trip", *owner)[1]
    assert not view["local_stale"] and view["run"]["progress"]["latest"]["next"] == old
    assert view["run"]["correction_review"]["rulings"] == [{"id": current, "type": "decision", "text": new}]
    for session in (SESSION, ()):
        assert "correction_review" not in cli(project, "assignment", "trip", *session)[1]["run"]
    public = cli(project, "status", "--work", "--ticket", "trip", *owner)[2]
    assert all(text not in public for text in (old, new, "Private sample", "correction_review"))
    code, exported, raw = cli(project, "assignment", "trip", "--export", *owner)
    assert code == 0 and exported["brief"] == BRIEF and new not in raw
    assert cli(project, "verify", "trip", *owner)[1]["verdict"] == "pass"
    assert cli(project, *append, "Expire after one stop", "--supersedes", current, "--pending")[0] == 0
    assert cli(project, *append, new, "--supersedes", current)[0] == 0
    assert "correction_review" not in cli(project, "assignment", "trip", *owner)[1]["run"]


def test_prepass_advice_tracks_only_replaced_answers_on_this_ticket(monkeypatch):
    from factory_cli import assume, intent

    answer = {"id": "I1", "type": "decision", "source": "prompt", "text": "trip: Keep transfers"}
    other = {**answer, "id": "I2", "text": "trip2: Count riders"}
    entries = [answer, other, {**other, "id": "I3", "text": "trip2: Count fares", "supersedes": ["I2"]},
               {**answer, "id": "I4", "type": "note", "text": "Check later", "supersedes": ["I1"]}]
    monkeypatch.setattr(intent, "read_entries", lambda _: entries)
    ctx, run = object(), {"ticket": "trip", "history": []}
    assert not assume.replacement_rulings(ctx, run)
    entries.append({**answer, "id": "I5", "text": "trip: Hide transfers", "supersedes": ["I1"]})
    assert assume.replacement_rulings(ctx, run) == [{"id": "I5", "type": "decision", "text": "trip: Hide transfers"}]
    assert not assume.unheld(run, ctx)
    run["history"].append({"event": "verdict", "detail": {"verdict": "pass"}})
    assert not assume.replacement_rulings(ctx, run)


def test_direct_answer_reaches_successor_before_first_pass(cli, project):
    start(cli, project)
    decision = ("intent", "append", "--type", "decision", "--ticket", "trip", "--text")
    old = BRIEF["decisions"][0]
    new = "Include training trips"
    first = cli(project, *decision, old)[1]["id"]
    assert record(cli, project)[0] == 0
    assert cli(project, "run", "release", "trip", *SESSION)[0] == 0
    owner = ("--session", "second")
    assert cli(project, "begin", "trip", *owner)[0] == 0
    replace = ("--supersedes", first)
    assert cli(project, *decision, new, *replace, "--pending")[0] == 0
    assert cli(project, *decision, old, *replace)[0] == 0
    same = cli(project, "assignment", "trip", *owner)[1]
    assert "correction_review" not in same["run"]

    current = cli(project, *decision, new, *replace)[1]["id"]
    view = cli(project, "assignment", "trip", *owner)[1]
    assert view["local"] == same["local"]
    before = same["dependencies"]
    selection = view["dependencies"]["selection"]
    reason = selection["reason"]
    assert view["dependencies"] == {**before, "selection": {**before["selection"], "reason": reason}}
    assert selection == cli(project, "next", "--ticket", "trip", *owner)[1]
    lookup = "sstack assignment trip --session second"
    assert lookup not in before["selection"]["reason"]
    assert reason.index(lookup) < reason.index("factory verify trip")
    assert old not in reason and new not in reason
    assert {row["text"] for row in view["run"]["correction_review"]["rulings"]} == {
        f"trip: {old}", f"trip: {new}"}
    assert new not in cli(project, "assignment", "trip", *SESSION)[2]
    assert new not in cli(project, "status", "--work", *owner)[2]
    latest = "Count trips only during service hours"
    assert cli(project, *decision, latest, "--supersedes", current)[0] == 0
    updated = cli(project, "assignment", "trip", *owner)[1]
    assert {row["text"] for row in updated["run"]["correction_review"]["rulings"]} == {
        f"trip: {old}", f"trip: {latest}"}


def test_assignment_shows_both_live_replacements_before_first_pass(cli, project):
    start(cli, project)
    assert cli(project, "assume", "trip", *SESSION, "--text", "All trips count (guess)")[0] == 0
    entry = cli(project, "strike", "trip", "1", *SESSION, stdin="Exclude weekends")[1]["entry"]
    append = ("intent", "append", "--type", "decision", "--supersedes", entry, "--text")
    assert cli(project, *append, "Include Sundays", "--pending")[0] == 0
    assert "correction_review" not in cli(project, "assignment", "trip", *SESSION)[1]["run"]
    expected = []
    for text in ("Exclude holidays", "Exclude Sundays"):
        item = cli(project, *append, text)[1]
        expected.append({"id": item["id"], "type": "decision", "text": text})
    assert cli(project, "intent", "append", "--type", "note", "--supersedes", entry, "--text", "Follow up")[0] == 0
    review = cli(project, "assignment", "trip", *SESSION)[1]["run"]["correction_review"]
    assert review["rulings"] == expected and "sstack intent show" in review["action"]


def test_note_replacing_one_duplicate_is_not_a_new_ruling(cli, project):
    start(cli, project)
    assert cli(project, "assume", "trip", *SESSION, "--text", "All days count (guess)")[0] == 0
    entry = cli(project, "strike", "trip", "1", *SESSION, stdin="Exclude weekends")[1]["entry"]
    assert cli(project, "intent", "append", "--type", "decision", "--text", "Exclude weekends")[0] == 0
    assert cli(project, "intent", "append", "--type", "note", "--supersedes", entry, "--text", "Open issue")[0] == 0
    assert "correction_review" not in cli(project, "assignment", "trip", *SESSION)[1]["run"]


def test_conflicting_replacement_prevents_settled_advice_before_verification(cli, project):
    start(cli, project)
    old, new = "Exclude weekends", "Include Sundays"
    assert cli(project, "assume", "trip", *SESSION, "--text", "All days count (guess)")[0] == 0
    entry = cli(project, "strike", "trip", "1", *SESSION, stdin=old)[1]["entry"]
    append = ("intent", "append", "--type", "decision", "--text")
    assert cli(project, *append, old)[0] == 0
    assert old in cli(project, "next", *SESSION)[1]["reason"]
    assert cli(project, *append, new, "--supersedes", entry)[0] == 0
    view = cli(project, "assignment", "trip", *SESSION)[1]
    assert [item["text"] for item in view["run"]["correction_review"]["rulings"]] == [old, new]
    advice = view["dependencies"]["selection"]["reason"]
    assert old not in advice and new not in advice and "intent show" in advice
    assert "factory verify trip" in advice and "commit" not in advice


def test_build_can_be_verified_before_a_commit(cli, project):
    start(cli, project)
    advice = cli(project, "next", *SESSION)[1]["reason"]
    assert "factory verify trip" in advice and "commit" not in advice


def test_python_cache_does_not_stale_a_review_but_sources_and_staged_files_do(cli, project):
    import py_compile
    from pathlib import Path

    start(cli, project)
    module = project / "routes.py"
    module.write_text("SHARED = True\n")
    git(project, "add", "routes.py")
    git(project, "commit", "-qm", "Check routes")
    assert record(cli, project)[0] == 0

    def check(stale):
        assert cli(project, "assignment", "trip", *SESSION)[1]["local_stale"] is stale
        code, answer, _ = cli(project, "assignment", "trip", "--export", *SESSION)
        if stale:
            assert code == 1 and answer["error"]["code"] == "stale_assignment"
        else:
            assert code == 0 and answer["brief"] == BRIEF

    check(False)
    cache = Path(py_compile.compile(str(module), doraise=True))
    saved = cache.read_bytes()
    check(False)
    orphan = cache.with_name("missing." + cache.name.split(".", 1)[1])
    orphan.write_bytes(saved)
    check(True)
    orphan.unlink()
    sibling = cache.with_name("note.py")
    sibling.write_text("edited = True\n")
    check(True)
    sibling.unlink()
    cache.unlink()
    cache.symlink_to(module)
    check(True)
    cache.unlink()
    cache.write_bytes(saved)
    git(project, "add", "-f", str(cache))
    check(True)
    assert cache.read_bytes() == saved


def test_handoff_separates_known_decisions_from_absent_work(cli, project):
    from test_queue import ticket
    from test_queue_revision import ok

    set_up(cli, project)
    ticket(project, "policy", "Boarding", "Private zone selection.", "id: zone\nlabels: [product-call]\n")
    ticket(project, "rule", "Hours", "Private cutoff.", "tier: high\n")
    ticket(project, "mail", "Letters", "Print invitations.", "after: [rule, zone, lost]\n")
    ticket(project, "release", "Seating", "Prepare the seating list.", "after: [mail, zone, names]\n")
    ticket(project, "names", "Name tags", "Print the name tags.")
    ok(project, cli, "queue", "sync")
    before = (project / ".factory/queue/state.json").read_bytes()
    for target, eligible in (("release", "names"), ("mail", None)):
        dependencies = ok(project, cli, "assignment", target, *SESSION)["dependencies"]
        assert dependencies["missing"] == ["lost"]
        choice = dependencies["selection"]
        assert choice["ticket"] == eligible
        assert set(choice["queue_waits"]) == {"zone", "rule"}
        assert "Private" not in str(dependencies)
        view = ok(project, cli, "status", "--work", "--ticket", target, *SESSION)
        assert view["missing"] == dependencies["missing"]
        assert view["selection"]["queue_waits"] == choice["queue_waits"]
    assert before == (project / ".factory/queue/state.json").read_bytes()


def test_handoff_keeps_decision_locations_without_selecting_another_goal(cli, project):
    from test_queue import ticket
    from test_queue_revision import ok

    ok(project, cli, "setup", "--portable", "--commit")
    ticket(project, "goal", "Posters", "Print the posters.")
    ticket(project, "policy", "Private title", "Private cutoff.", "id: rule\nlabels: [product-call]\n")
    ticket(project, "mail", "Letters", "Print invitations.", "after: [rule, lost]\n")
    ticket(project, "release", "Seating", "Prepare the seating list.", "after: [mail, names]\n")
    ticket(project, "names", "Name tags", "Print the name tags.")
    ok(project, cli, "queue", "sync")
    before = (project / ".factory/queue/state.json").read_bytes()
    env = {"CLAUDE_CODE_SESSION_ID": "host"}
    ok(project, cli, "focus", "--ticket", "goal", *SESSION, env=env)
    view = ok(project, cli, "assignment", "release", *SESSION, env=env)
    assert "Prepare the seating list." in view["local_ticket"]
    dependencies = view["dependencies"]
    assert dependencies["missing"] == ["lost"]
    choice = dependencies["selection"]
    assert choice["ticket"] is None and choice["focus_conflict"] == "goal"
    assert set(choice["queue_waits"]) == {"rule"}
    assert "Private" not in str(dependencies)
    assert ok(project, cli, "focus", *SESSION, env=env)["ticket"] == "goal"
    assert before == (project / ".factory/queue/state.json").read_bytes()


def test_handoff_keeps_queue_waits_when_the_day_is_spent(cli, project, monkeypatch):
    from unittest.mock import patch
    from conftest import PLUGIN
    from factory_cli import assignment, fuel, runs
    from factory_cli.common import Context
    from test_queue import ticket
    from test_queue_revision import ok

    ok(project, cli, "setup", "--portable", "--commit")
    ticket(project, "rule", "Deadline", "Private cutoff.", "tier: high\n")
    ticket(project, "mail", "Letters", "Print invitations.", "after: [rule, lost, route]\n")
    ticket(project, "route", "Route", "Private delivery route.")
    ok(project, cli, "queue", "sync")
    ok(project, cli, "begin", "route", *SESSION, "--lane", "fast")
    ok(project, cli, "run", "advance", "route", "parked", *SESSION, "--question", "Private route?")
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    monkeypatch.setattr(fuel, "binds", lambda ctx, host=None: True)
    monkeypatch.setattr(fuel, "day_over", lambda ctx: True)
    with patch.object(runs, "list_runs", wraps=runs.list_runs) as history:
        dependencies = assignment.blockers(Context(project, PLUGIN), "mail", "owner")
        assert history.call_count == 1
    assert dependencies["missing"] == ["lost"]
    choice = dependencies["selection"]
    assert choice["ticket"] is None and "fuel cap" in choice["reason"]
    assert set(choice["queue_waits"]) == {"rule"}
    assert dependencies["run_waits"]["route"].endswith("sstack run show route --question")
    assert "Private" not in str(dependencies)


def test_parked_prerequisite_is_visible_until_approval_without_changing_focus(cli, project):
    from test_queue import ticket
    from test_queue_revision import ok

    ok(project, cli, "setup", "--portable", "--commit")
    ticket(project, "pricing", "Prices", "Private price rule.", "review: high\n")
    ticket(project, "ledger", "Totals", "Show totals.", "after: [pricing, absent]\n")
    ticket(project, "report", "Report", "List totals.", "after: [ledger, date]\n")
    ticket(project, "date", "Date", "Print the date.")
    ok(project, cli, "queue", "sync")
    busy = ("--session", "other")
    ok(project, cli, "focus", "--ticket", "date", *busy)
    ok(project, cli, "begin", "pricing", *SESSION)
    advance = ("run", "advance", "pricing")
    request = ok(project, cli, *advance, "parked", *SESSION, "--question", "Private approval?",
                 "--plan", "Private price rule.")["plan_request"]

    def inspect():
        ordinary = ok(project, cli, "assignment", "report", *SESSION)["dependencies"]
        view = ok(project, cli, "assignment", "report", *busy)["dependencies"]
        assert ordinary["missing"] == view["missing"] == ["absent"]
        assert view["selection"] == {"ticket": None, "focus_conflict": "date"}
        assert "Private" not in str(view) and request["id"] not in str(view)
        assert ordinary.get("run_waits") == view.get("run_waits")
        return ordinary["selection"]["ticket"], view

    before = ok(project, cli, "run", "show", "pricing")
    candidate, blocked = inspect()
    assert candidate == "date"
    assert set(blocked["run_waits"]) == {"pricing"}
    note = blocked["run_waits"]["pricing"]
    lookup = "sstack run show pricing --question"
    assert "plan" in note and note.endswith(lookup)
    assert ok(project, cli, *lookup.split()[1:], *busy)["plan_request"] == request
    assert "run_waits" not in ok(project, cli, "assignment", "date", *busy)["dependencies"]
    assert ok(project, cli, "run", "show", "pricing") == before

    ok(project, cli, *advance, "ground", *SESSION, "--approve-plan", request["id"])
    candidate, resolved = inspect()
    assert candidate == "pricing" and "run_waits" not in resolved
    assert ok(project, cli, "focus", *busy)["ticket"] == "date"
