"""A draft belongs to the claimed run. Only freeze executes it before the build."""

import json
from pathlib import Path

import pytest
from conftest import git
from test_lean import ALWAYS_PASSES, DISCRIMINATING, SESSION, TICKET, begin, example, setup_committed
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
    refused(cli, started)
    assert path.read_text() == "pending\n"
    git(started, "add", "README.md")
    path.write_bytes(original)
    refused(cli, started)
    assert path.read_bytes() == original and git(started, "show", ":README.md") == "pending"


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
    refused(cli, started, json.dumps({**FILES, "accept-hello.py": "pass\n"}))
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
