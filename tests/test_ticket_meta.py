"""Ticket frontmatter `after` and `kind` (ARCHITECTURE.md AD-5), and how `factory next` honours after (AD-16)."""

from __future__ import annotations

from pathlib import Path

from conftest import RED
from factory_cli.common import dumps


def ticket(project: Path, cli, tid: str, front: str = "", freeze: bool = True) -> None:
    base = project / ".factory" / "tickets" / tid
    (base / "examples").mkdir(parents=True)
    (base / "examples" / "accept-basic.md").write_text(RED)
    (base / "examples" / "reject-basic.md").write_text(RED)
    if front:
        (base / "ticket.md").write_text(f"---\n{front}\n---\n# {tid}\n", encoding="utf-8")
    if freeze:
        code, _, out = cli(project, "freeze", tid)
        assert code == 0, out


def set_phase(project: Path, tid: str, phase: str) -> None:
    runs_dir = project / ".factory" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    record = {
        "schema": 1, "ticket": tid, "phase": phase, "branch": "b", "base_sha": "abc123",
        "intent_version": 0, "tier": "low", "attempts": 0, "budget": {"max_attempts": 3},
        "question": None, "claim": None,
        "history": [{"event": "created", "at": "2026-01-01T00:00:00Z"}],
    }
    (runs_dir / f"{tid}.json").write_text(dumps(record), encoding="utf-8")


def nxt(project: Path, cli) -> dict:
    code, data, out = cli(project, "next")
    assert code == 0, out
    return data


# ---- ticket show and validation ------------------------------------------------

def test_show_defaults_without_ticket_md(project, cli):
    ticket(project, cli, "T1")
    code, data, _ = cli(project, "ticket", "show", "T1")
    assert (code, data) == (0, {"ticket": "T1", "kind": "feature", "after": [], "frozen": True})


def test_show_exposes_after_and_kind(project, cli):
    ticket(project, cli, "T2", "kind: bug\nafter: [T1, 'T0']", freeze=False)
    _, data, _ = cli(project, "ticket", "show", "T2")
    assert data == {"ticket": "T2", "kind": "bug", "after": ["T1", "T0"], "frozen": False}


def test_unknown_kind_is_refused(project, cli):
    ticket(project, cli, "T1", "kind: chore", freeze=False)
    code, data, _ = cli(project, "freeze", "T1")
    assert (code, data["error"]["code"]) == (1, "invalid_kind")


def test_non_list_after_is_refused(project, cli):
    ticket(project, cli, "T1", "after: T0", freeze=False)
    code, data, _ = cli(project, "ticket", "show", "T1")
    assert (code, data["error"]["code"]) == (1, "invalid_after")


def test_bad_id_in_after_is_refused(project, cli):
    ticket(project, cli, "T1", "after: [../x]", freeze=False)
    code, data, _ = cli(project, "freeze", "T1")
    assert (code, data["error"]["code"]) == (1, "invalid_after")


def test_show_missing_ticket_is_not_found(project, cli):
    code, data, _ = cli(project, "ticket", "show", "nope")
    assert (code, data["error"]["code"]) == (1, "not_found")


# ---- next honours after --------------------------------------------------------

def test_blocked_until_dependency_done(project, cli):
    ticket(project, cli, "A")
    ticket(project, cli, "B", "after: [A]")
    set_phase(project, "A", "build")
    assert nxt(project, cli)["ticket"] == "A"


def test_unblocked_once_dependency_done(project, cli):
    ticket(project, cli, "A")
    ticket(project, cli, "B", "after: [A]")
    set_phase(project, "A", "done")
    assert nxt(project, cli)["ticket"] == "B"


def test_blocked_with_a_run_of_its_own(project, cli):
    ticket(project, cli, "A")
    ticket(project, cli, "B", "after: [A]")
    set_phase(project, "A", "verify")
    set_phase(project, "B", "build")
    assert nxt(project, cli)["ticket"] == "A"


def test_parked_dependency_keeps_it_blocked(project, cli):
    ticket(project, cli, "A")
    ticket(project, cli, "B", "after: [A]")
    set_phase(project, "A", "parked")
    data = nxt(project, cli)
    assert data["ticket"] is None
    assert "B (after A)" in data["reason"]


def test_unknown_dependency_blocks(project, cli):
    ticket(project, cli, "B", "after: [ghost]")
    data = nxt(project, cli)
    assert data["ticket"] is None
    assert "B (after ghost)" in data["reason"]


def test_reason_names_every_blocking_id(project, cli):
    ticket(project, cli, "A")
    ticket(project, cli, "C", "after: [A, X]")
    set_phase(project, "A", "parked")
    reason = nxt(project, cli)["reason"]
    assert "C (after A, X)" in reason and "parked" in reason


def test_only_unfinished_ids_are_named(project, cli):
    ticket(project, cli, "A")
    ticket(project, cli, "C", "after: [A, X]")
    set_phase(project, "A", "done")
    reason = nxt(project, cli)["reason"]
    assert "C (after X)" in reason


def test_invalid_frontmatter_is_skipped_and_named(project, cli):
    ticket(project, cli, "A")
    set_phase(project, "A", "build")
    (project / ".factory" / "tickets" / "A" / "ticket.md").write_text("---\nkind: chore\n---\n")
    data = nxt(project, cli)
    assert data["ticket"] is None
    assert "invalid" in data["reason"] and "A" in data["reason"]
