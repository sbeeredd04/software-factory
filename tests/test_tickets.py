"""Frozen acceptance examples (ARCHITECTURE.md AD-7): freeze, verify-lock, frozen_ticket_for."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from factory_cli import tickets
from factory_cli.common import Context, dumps
from conftest import PLUGIN, RED


def make_ticket(root: Path, ticket: str = "T-1", reject: bool = True) -> Path:
    examples = root / ".factory" / "tickets" / ticket / "examples"
    examples.mkdir(parents=True)
    (examples / "accept-basic.md").write_text(RED, encoding="utf-8")
    if reject:
        (examples / "reject-empty.md").write_text(RED, encoding="utf-8")
    return examples


def add_run(root: Path, ticket: str, phase: str) -> None:
    runs_dir = root / ".factory" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    record = {
        "schema": 1, "ticket": ticket, "phase": phase, "branch": "b", "base_sha": "0000",
        "intent_version": 0, "tier": "low", "attempts": 0, "budget": {"max_attempts": 3},
        "question": None, "claim": None, "history": [],
    }
    (runs_dir / f"{ticket}.json").write_text(dumps(record), encoding="utf-8")


def ctx_for(root: Path) -> Context:
    return Context(project=root, plugin_root=PLUGIN)


def test_freeze_writes_lock_with_stable_hashes(project, cli):
    examples = make_ticket(project)
    code, data, _ = cli(project, "freeze", "T-1")
    assert code == 0
    expected = hashlib.sha256(RED.encode()).hexdigest()
    assert data["files"]["examples/accept-basic.md"] == expected
    lock = json.loads((examples.parent / "examples.lock").read_text(encoding="utf-8"))
    assert lock == {"schema": 1, "kind": "feature", "files": data["files"], "red_at_freeze": data["fails_today"]}


def test_hashes_are_stable_across_runs(project):
    make_ticket(project)
    base = project / ".factory" / "tickets" / "T-1"
    assert tickets.hash_examples(base) == tickets.hash_examples(base)


def test_verify_lock_clean(project, cli):
    make_ticket(project)
    cli(project, "freeze", "T-1")
    code, data, _ = cli(project, "verify-lock", "T-1")
    assert (code, data) == (0, {"ok": True, "mismatches": []})


def test_verify_lock_ignores_bytecode_from_running_examples(project, cli):
    examples = make_ticket(project)
    cli(project, "freeze", "T-1")
    (examples / "__pycache__").mkdir()
    (examples / "__pycache__" / "test_x.cpython-312.pyc").write_bytes(b"\x00")
    code, data, _ = cli(project, "verify-lock", "T-1")
    assert (code, data) == (0, {"ok": True, "mismatches": []})


def test_verify_lock_detects_changed(project, cli):
    examples = make_ticket(project)
    cli(project, "freeze", "T-1")
    (examples / "accept-basic.md").write_text("weakened\n", encoding="utf-8")
    code, data, _ = cli(project, "verify-lock", "T-1")
    assert code == 0
    assert data == {"ok": False, "mismatches": [{"path": "examples/accept-basic.md", "reason": "changed"}]}


def test_verify_lock_detects_missing(project, cli):
    examples = make_ticket(project)
    cli(project, "freeze", "T-1")
    (examples / "reject-empty.md").unlink()
    _, data, _ = cli(project, "verify-lock", "T-1")
    assert data["mismatches"] == [{"path": "examples/reject-empty.md", "reason": "missing"}]


def test_verify_lock_detects_extra(project, cli):
    examples = make_ticket(project)
    cli(project, "freeze", "T-1")
    (examples / "sub").mkdir()
    (examples / "sub" / "accept-new.md").write_text("x\n", encoding="utf-8")
    _, data, _ = cli(project, "verify-lock", "T-1")
    assert data["mismatches"] == [{"path": "examples/sub/accept-new.md", "reason": "extra"}]


def test_verify_lock_without_lock_exits_1(project, cli):
    make_ticket(project)
    code, data, _ = cli(project, "verify-lock", "T-1")
    assert (code, data["error"]["code"]) == (1, "no_lock")


def test_freeze_refuses_without_reject_case(project, cli):
    make_ticket(project, reject=False)
    code, data, _ = cli(project, "freeze", "T-1")
    assert (code, data["error"]["code"]) == (1, "missing_examples")
    assert not (project / ".factory" / "tickets" / "T-1" / "examples.lock").exists()


def test_freeze_accepts_no_reject_note(project, cli):
    examples = make_ticket(project, reject=False)
    (examples / "NO_REJECT.md").write_text("every input is valid\n", encoding="utf-8")
    code, _, _ = cli(project, "freeze", "T-1")
    assert code == 0


def test_freeze_refuses_without_accept_case(project, cli):
    examples = make_ticket(project)
    (examples / "accept-basic.md").unlink()
    code, data, _ = cli(project, "freeze", "T-1")
    assert (code, data["error"]["code"]) == (1, "missing_examples")


def test_freeze_refuses_missing_examples_dir(project, cli):
    code, data, _ = cli(project, "freeze", "T-9")
    assert (code, data["error"]["code"]) == (1, "not_found")


def test_traversal_id_refused(project, cli):
    for bad in ("../x", "..", "a/b", ".hidden", "a..b"):
        code, data, _ = cli(project, "freeze", bad)
        assert (code, data["error"]["code"]) == (1, "invalid_ticket"), bad


def test_refreeze_allowed_without_run_record(project, cli):
    make_ticket(project)
    cli(project, "freeze", "T-1")
    code, _, _ = cli(project, "freeze", "T-1")
    assert code == 0


def test_refreeze_allowed_in_intake(project, cli):
    make_ticket(project)
    cli(project, "freeze", "T-1")
    add_run(project, "T-1", "intake")
    code, _, _ = cli(project, "freeze", "T-1")
    assert code == 0


def test_refreeze_refused_after_intake(project, cli):
    examples = make_ticket(project)
    cli(project, "freeze", "T-1")
    add_run(project, "T-1", "build")
    (examples / "accept-basic.md").write_text("weakened\n", encoding="utf-8")
    code, data, _ = cli(project, "freeze", "T-1")
    assert (code, data["error"]["code"]) == (1, "already_frozen")


def test_frozen_ticket_for_matches_examples_and_lock(project):
    ctx = ctx_for(project)
    assert tickets.frozen_ticket_for(ctx, ".factory/tickets/T-1/examples/accept-a.md") == "T-1"
    assert tickets.frozen_ticket_for(ctx, ".factory/tickets/T-1/examples") == "T-1"
    assert tickets.frozen_ticket_for(ctx, project / ".factory/tickets/T-1/examples.lock") == "T-1"


def test_frozen_ticket_for_resolves_dotdot(project):
    ctx = ctx_for(project)
    sneaky = "src/../.factory/tickets/T-1/examples/accept-a.md"
    assert tickets.frozen_ticket_for(ctx, sneaky) == "T-1"


def test_frozen_ticket_for_ignores_other_paths(project):
    ctx = ctx_for(project)
    assert tickets.frozen_ticket_for(ctx, ".factory/tickets/T-1/ticket.md") is None
    assert tickets.frozen_ticket_for(ctx, ".factory/tickets/T-1/sub/examples.lock") is None
    assert tickets.frozen_ticket_for(ctx, ".factory/runs/T-1.json") is None
    assert tickets.frozen_ticket_for(ctx, "src/examples/accept-a.md") is None
    assert tickets.frozen_ticket_for(ctx, "/etc/passwd") is None
