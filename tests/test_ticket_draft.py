"""A draft belongs to the claimed run. Only freeze executes it before the build."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import CLI, git
from factory_cli import tickets
from test_lean import ALWAYS_PASSES, ASK, DISCRIMINATING, SESSION, TICKET, begin, example, setup_committed
from test_seal_completes import verify

FOLDER = Path(".factory/tickets") / TICKET
ACCEPT = """from pathlib import Path
Path('../ran').touch()
assert Path('greeting.txt').read_text() == 'hello'
"""
FILES = {"accept-hello.py": ACCEPT, "NO_REJECT.md": "One fixed greeting for café visitors.\n"}
BODY = json.dumps(FILES, ensure_ascii=False)


@pytest.fixture
def started(cli, project):
    setup_committed(cli, project)
    code, data, _ = begin(cli, project, "--lane", "fast")
    assert code == 0 and data["phase"] == "build", data
    return project


def draft(cli, project, body=BODY, session=SESSION):
    return cli(project, "ticket", "draft", TICKET, "--session", session, stdin=body)[:2]


def state(project):
    """Keep the ticket, run and claim, including empty folders and links."""
    return {p: p.readlink() if p.is_symlink() else p.read_bytes() if p.is_file() else None
            for folder in ("tickets", "runs") for p in (project / ".factory" / folder).rglob("*")}


def refused(cli, project, body=BODY, session=SESSION):
    before = state(project)
    code, data = draft(cli, project, body, session)
    assert code == 1 and data["error"]["code"], data
    assert state(project) == before
    return data["error"]


def test_draft_help_example_stages_and_freezes(cli, started):
    help_text = subprocess.check_output(
        [sys.executable, str(CLI), "ticket", "draft", "--help"], cwd=started, text=True,
    )
    assert "stdin" in help_text and "reject-*" in help_text
    body = help_text[help_text.index("{"):help_text.rindex("}") + 1]
    code, result = draft(cli, started, body)
    assert code == 0 and result["frozen"] is False, result
    for name, text in json.loads(body).items():
        assert (started / FOLDER / "examples" / name).read_text() == text
    code, result, _ = cli(started, "freeze", TICKET, "--before-build")
    assert code == 0 and result["fails_today"]["examples/accept-hello.sh"], result
    (started / "greeting.txt").write_text("hello\n")
    code, result = verify(cli, started)
    assert code == 0 and result["verdict"] == "pass", result


def test_draft_waits_for_freeze_before_running_or_spending_an_attempt(cli, started, tmp_path):
    folder = started / FOLDER
    ticket = (folder / "ticket.md").read_bytes()
    code, data = draft(cli, started)
    assert code == 0 and (data["ticket"], data["files"], data["frozen"]) == (TICKET, sorted(FILES), False), data
    assert {p.name: p.read_bytes() for p in (folder / "examples").iterdir()} == {k: v.encode() for k, v in FILES.items()}
    assert (folder / "ticket.md").read_bytes() == ticket and not (folder / "examples.lock").exists()
    assert not (tmp_path / "ran").exists()
    before = state(started)
    code, data = verify(cli, started)
    assert (code, data["error"]["code"]) == (1, "unfrozen_examples"), data
    assert state(started) == before and not (tmp_path / "ran").exists()

    code, data, _ = cli(started, "freeze", TICKET, "--before-build")
    assert code == 0 and data["fails_today"]["examples/accept-hello.py"], data
    assert (tmp_path / "ran").exists()
    (started / "greeting.txt").write_text("hello")
    code, data = verify(cli, started)
    assert (code, data["verdict"]) == (0, "pass"), data
    assert any(e["check"].endswith("/accept-hello.py") and e["result"] == "pass" for e in data["evidence"])


def test_an_existing_draft_is_neither_replaced_nor_extended(cli, started):
    pair = {"accept-hello.py": ACCEPT, "reject-empty.py": "assert False\n"}
    assert draft(cli, started, json.dumps(pair))[0] == 0
    refused(cli, started, json.dumps({**FILES, "accept-hello.py": "pass\n"}))
    refused(cli, started, json.dumps({"accept-other.py": ACCEPT, "reject-other.py": "pass\n"}))


def test_a_bad_batch_leaves_no_partial_draft(cli, started, tmp_path):
    for body in ("{", "[]", "{}", '{"accept-a.py":"pass"}', '{"NO_REJECT.md":"always"}',
                 '{"accept-a.py":"first","accept-a.py":"second","NO_REJECT.md":"always"}'):
        refused(cli, started, body)
    outside = tmp_path / "accept-elsewhere.py"
    for name in (str(outside), "../ticket.md", "accept-a/b.py", r"accept-a\b.py", "./accept-hello.py", "accept-Hello.py",
                 "examples.lock", "helper.py"):
        refused(cli, started, json.dumps({**FILES, name: "pass\n"}))
    assert not outside.exists()
    for value in (None, 42, "", "   "):
        refused(cli, started, json.dumps({**FILES, "accept-b.py": value}))
    assert draft(cli, started)[0] == 0


def test_an_older_ticket_cannot_be_redrafted_even_if_its_lock_disappears(cli, started, tmp_path):
    folder = started / FOLDER
    example(started, DISCRIMINATING)
    refused(cli, started)
    assert cli(started, "freeze", TICKET)[0] == 0
    (folder / "examples").rename(tmp_path / "saved")
    refused(cli, started)
    (folder / "examples.lock").rename(tmp_path / "lock")
    refused(cli, started)
    (tmp_path / "saved").rename(folder / "examples")
    (tmp_path / "lock").rename(folder / "examples.lock")
    assert cli(started, "verify-lock", TICKET)[1]["ok"]


def test_a_wrong_or_released_session_cannot_draft(cli, started):
    refused(cli, started, session="other")
    assert cli(started, "run", "release", TICKET, "--session", SESSION)[0] == 0
    refused(cli, started)


@pytest.mark.parametrize("part", [FOLDER.parent, FOLDER, FOLDER / "examples"])
def test_drafting_never_follows_a_link(cli, started, tmp_path, part):
    link, target = started / part, tmp_path / "outside"
    if link.exists():
        link.rename(target)
    else:
        target.mkdir()
    link.symlink_to(target, target_is_directory=True)
    before = list(target.rglob("*"))
    refused(cli, started)
    assert link.is_symlink() and list(target.rglob("*")) == before


def test_wrong_branch_or_dirty_product_blocks_drafting_without_discarding_work(cli, started):
    git(started, "switch", "-q", "main")
    refused(cli, started)
    assert git(started, "branch", "--show-current") == "main"
    git(started, "switch", "-q", f"factory/{TICKET}")
    path = started / "README.md"
    original = path.read_bytes()
    path.write_text("pending\n")
    error = refused(cli, started)
    assert error["code"] == "baseline_changed" and error["message"].endswith(tickets.VERIFY_WITH_TESTS)
    assert path.read_text() == "pending\n"
    git(started, "add", "README.md")
    path.write_bytes(original)
    refused(cli, started)
    assert path.read_bytes() == original and git(started, "show", ":README.md") == "pending"


def test_project_tests_before_the_first_draft_can_verify_normally(cli, project, tmp_path):
    from test_lean import RUNNER, VALUE_TEST, checked_project, results

    checked_project(cli, project, RUNNER, {})
    test = project / "test_value.py"
    test.write_text(VALUE_TEST)
    error = refused(cli, project)
    assert error["code"] == "baseline_changed"
    assert test.read_text() == VALUE_TEST and not (tmp_path / "ran").exists()
    (project / "app.py").write_text("VALUE = 2\nOTHER = 1\n")
    code, data = verify(cli, project)
    assert code == 0 and data["verdict"] == "pass" and results(data, "change-test") == ["pass"], data
    assert test.name in error["message"] and error["message"].endswith(tickets.VERIFY_WITH_TESTS)


@pytest.mark.parametrize("lane", ["full", "high"])
def test_dirty_first_draft_keeps_the_plan_and_required_approval(cli, project, lane):
    setup_committed(cli, project)
    assert begin(cli, project, "--lane", lane)[1]["phase"] == "plan"
    (project / "README.md").write_text("pending\n")
    error = refused(cli, project)
    assert error["code"] == "baseline_changed"
    assert error["message"].endswith(tickets.CONTINUE_PLAN)
    if lane == "high":
        code, data, _ = cli(project, "run", "advance", TICKET, "build", "--session", SESSION)
        assert code == 1 and data["error"]["code"] == "approval_required", data


def test_a_published_draft_can_still_freeze_after_unrelated_edits(cli, started):
    assert draft(cli, started)[0] == 0
    readme = started / "README.md"
    readme.write_text("pending\n")
    before = state(started)
    code, data, _ = cli(started, "freeze", TICKET, "--before-build")
    assert code == 1 and data["error"]["code"] == "baseline_changed", data
    assert data["error"]["message"].endswith(tickets.FREEZE_PUBLISHED)
    assert state(started) == before
    code, data, _ = cli(started, "freeze", TICKET)
    assert code == 0 and "baseline" not in data and data["fails_today"]["examples/accept-hello.py"], data
    assert readme.read_text() == "pending\n"


def test_interrupted_batch_can_be_submitted_without_partial_evidence(cli, started, tmp_path):
    folder = started / FOLDER
    for fault in ("enospc", "ebusy", "kill"):
        code, _, _ = cli(started, "ticket", "draft", TICKET, "--session", SESSION, stdin=BODY,
                         env={"FACTORY_FAULT": f"{fault}:NO_REJECT.md"})
        assert code != 0
        assert not (folder / "examples").exists() and not (folder / "examples.lock").exists()
        assert not (tmp_path / "ran").exists()
    assert draft(cli, started)[0] == 0
    refused(cli, started)
    code, data, _ = cli(started, "run", "advance", TICKET, "verify", "--session", SESSION)
    assert code == 1 and data["error"]["code"] == "unfrozen_examples"
    assert cli(started, "freeze", TICKET, "--before-build")[0] == 0


def test_expired_claim_does_not_renew_or_take_over(cli, started):
    before = state(started)
    code, data, _ = cli(started, "ticket", "draft", TICKET, "--session", SESSION, stdin=BODY,
                        env={"FACTORY_NOW": "2026-01-02T00:00:00Z"})
    assert code == 1 and data["error"]["code"] == "claim_expired"
    assert state(started) == before


def test_full_plan_cannot_become_a_new_fast_draft_by_changing_lane(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project, "--lane", "full")[1]["phase"] == "plan"
    assert begin(cli, project, "--lane", "fast")[1]["phase"] == "build"
    refused(cli, project)


def test_missing_submission_can_only_be_restored_with_the_same_bytes(cli, started, tmp_path):
    folder = started / FOLDER / "examples"
    assert draft(cli, started)[0] == 0
    folder.rename(tmp_path / "put-aside")
    path = started / "README.md"
    original = path.read_bytes()
    path.write_text("pending\n")
    error = refused(cli, started)
    assert error["code"] == "baseline_changed" and path.read_text() == "pending\n"
    assert error["message"].endswith(tickets.RESTORE_DRAFT)
    path.write_bytes(original)
    changed = refused(cli, started, json.dumps({**FILES, "accept-hello.py": "pass\n"}))
    assert changed["code"] == "draft_changed"
    before = state(started)
    code, data = verify(cli, started)
    assert code == 1 and data["error"]["code"] == "unfrozen_examples"
    assert state(started) == before
    assert draft(cli, started)[0] == 0
    (folder / "accept-hello.py").write_text(ACCEPT + "\n")
    code, data, _ = cli(started, "freeze", TICKET, "--before-build")
    assert code == 1 and data["error"]["code"] == "draft_changed"
    assert not (tmp_path / "ran").exists()
    (folder / "accept-hello.py").write_text(ACCEPT)
    assert cli(started, "freeze", TICKET, "--before-build")[0] == 0
    assert cli(started, "freeze", TICKET, "--undo")[0] == 0
    (folder / "accept-hello.py").write_text(ACCEPT + "\n")
    assert cli(started, "freeze", TICKET, "--before-build")[0] == 0
    assert cli(started, "run", "advance", TICKET, "verify", "--session", SESSION)[0] == 0
    assert cli(started, "freeze", TICKET, "--undo")[1]["error"]["code"] == "already_frozen"


def test_undo_write_failure_preserves_the_existing_lock(cli, started):
    assert draft(cli, started)[0] == 0
    assert cli(started, "freeze", TICKET, "--before-build")[0] == 0
    before = state(started)
    code, _, _ = cli(started, "freeze", TICKET, "--undo",
                     env={"FACTORY_FAULT": f"enospc:runs/{TICKET}.json"})
    assert code != 0 and before == state(started)
    assert cli(started, "verify-lock", TICKET)[1]["ok"]
    assert cli(started, "freeze", TICKET, "--undo")[0] == 0


def test_bytecode_of_a_removed_case_does_not_block_a_guide_edit(cli, started):
    examples = started / FOLDER / "examples"
    cache = examples / "__pycache__"
    cache.mkdir(parents=True)
    (cache / "accept-hello.cpython-311.pyc").write_bytes(b"cached")
    (examples / "reject-empty.pyc").write_bytes(b"cached")
    (started / "README.md").write_text("Expanded guide.\n")
    code, data = verify(cli, started)
    assert (code, data.get("verdict")) == (0, "pass"), data
    assert (cache / "accept-hello.cpython-311.pyc").read_bytes() == b"cached"


def test_rejected_submission_preserves_the_draft_and_directs_corrections_to_intake(cli, started):
    files = {"accept-greeting.sh": ALWAYS_PASSES, "NO_REJECT.md": "No new refusal."}
    assert draft(cli, started, json.dumps(files))[0] == 0
    before = state(started)
    code, data, _ = cli(started, "freeze", TICKET, "--before-build")
    assert code == 1 and data["error"]["code"] == "unusable_example"
    message = data["error"]["message"].lower()
    assert "park" in message and "intake" in message and "correct it and freeze again" not in message
    assert state(started) == before


def test_fix_a_misplaced_example_before_the_first_submission(cli, started, tmp_path):
    before = state(started)
    cases = {"accept-other.py": ACCEPT, "NO_REJECT.md": "No new refusal."}
    for where in ("README.md", "../outside.py", str(tmp_path / "absolute.py")):
        cases["accept-greeting.py"] = f"# run: python3 check.py\n# at: {where}\n{ACCEPT}"
        code, data = draft(cli, started, json.dumps(cases))
        assert code == 1 and data["error"]["code"] == "invalid_draft", data
        assert "accept-greeting.py" in data["error"]["message"] and "unused" in data["error"]["message"]
        assert state(started) == before and not (tmp_path / "ran").exists()
        assert (started / "README.md").read_text() == "test\n"

    cases["accept-greeting.py"] = f"# run: python3 check.py\n# at: check.py\n{ACCEPT}"
    assert draft(cli, started, json.dumps(cases))[0] == 0
    assert not (tmp_path / "ran").exists() and not (started / "check.py").exists()
    code, result, _ = cli(started, "freeze", TICKET, "--before-build")
    assert code == 0 and len(result["fails_today"]) == 2, result
    assert (tmp_path / "ran").exists() and not (started / "check.py").exists()
    (started / "greeting.txt").write_text("hello")
    code, data = verify(cli, started)
    assert (code, data["verdict"]) == (0, "pass"), data
    assert any(e["check"].endswith("/accept-greeting.py") and e["result"] == "pass" for e in data["evidence"])


@pytest.mark.parametrize(("name", "text"), [
    ("accept-receipt.js", "throw Error('receipt missing')\n"),
    ("reject-invalid.py", "# run:   \nassert False\n"),
])
def test_missing_example_command_can_be_fixed_on_the_same_ticket(cli, started, tmp_path, name, text):
    ticket = started / FOLDER / "ticket.md"
    original = ticket.read_text()
    assert ASK in original
    batch = dict(FILES)
    if name.startswith("reject-"):
        del batch["NO_REJECT.md"]
    batch[name] = text
    before = state(started)
    code, data = draft(cli, started, json.dumps(batch))
    assert code == 1 and data["error"]["code"] == "invalid_draft", data
    message = data["error"]["message"]
    assert name in message and "run:" in message and "No draft was recorded" in message
    assert state(started) == before
    batch[name] = "# run: test -f greeting.txt\n"
    assert draft(cli, started, json.dumps(batch))[0] == 0
    assert not (tmp_path / "ran").exists()
    code, data, _ = cli(started, "freeze", TICKET, "--before-build")
    assert code == 0 and f"examples/{name}" in data["fails_today"], data
    assert ticket.read_text() == original
    assert (tmp_path / "ran").exists()


def test_a_placement_error_cannot_replace_an_interrupted_draft(cli, started, tmp_path):
    assert draft(cli, started)[0] == 0
    (started / FOLDER / "examples").rename(tmp_path / "saved")
    before = state(started)
    files = dict(FILES, **{"accept-bad.py": "# run: exit 1\n# at: README.md\n"})
    code, data = draft(cli, started, json.dumps(files))
    assert code == 1 and data["error"]["code"] == "draft_changed", data
    assert state(started) == before
    assert draft(cli, started)[0] == 0


def test_restoring_a_record_keeps_a_later_placement_conflict_for_freeze(cli, started, tmp_path):
    git(started, "config", "core.excludesFile", str(tmp_path / "ignore"))
    (tmp_path / "ignore").write_text("check.py\n")
    body = json.dumps({"accept-edge.py": "# run: python3 check.py\n# at: check.py\nassert False\n",
                       "NO_REJECT.md": "No new refusal."})
    assert draft(cli, started, body)[0] == 0
    (started / FOLDER / "examples").rename(tmp_path / "backup")
    (started / "check.py").write_text("keep me")
    assert draft(cli, started, body)[0] == 0
    code, data, _ = cli(started, "freeze", TICKET, "--before-build")
    assert code == 1 and data["error"]["code"] == "unusable_example", data
    assert "already exists" in data["error"]["message"]
    assert (started / "check.py").read_text() == "keep me"
    assert not (started / FOLDER / "examples.lock").exists()
