"""Tests for `factory next` (SPINE AD-16): which ticket the loop works on next."""

from __future__ import annotations

from pathlib import Path

LATER = {"FACTORY_NOW": "2026-01-01T02:00:00Z"}  # past the default 60-minute lease


def create(project: Path, cli, ticket: str, at: str) -> None:
    code, _, out = cli(project, "run", "create", ticket, "--branch", f"b-{ticket}",
                       "--base-sha", "abc123", env={"FACTORY_NOW": at})
    assert code == 0, out


def claim(project: Path, cli, ticket: str, session: str) -> None:
    code, _, out = cli(project, "run", "claim", ticket, "--session", session)
    assert code == 0, out


def park(project: Path, cli, ticket: str) -> None:
    claim(project, cli, ticket, "s-park")
    for phase, extra in (("intake", ()), ("parked", ("--question", "Which API?"))):
        code, _, out = cli(project, "run", "advance", ticket, phase, "--session", "s-park", *extra)
        assert code == 0, out
    cli(project, "run", "release", ticket, "--session", "s-park")


def freeze(project: Path, cli, ticket: str) -> None:
    examples = project / ".factory" / "tickets" / ticket / "examples"
    examples.mkdir(parents=True)
    (examples / "accept-basic.md").write_text("accept\n")
    (examples / "reject-basic.md").write_text("reject\n")
    code, _, out = cli(project, "freeze", ticket)
    assert code == 0, out


def nxt(project: Path, cli, *extra: str, env: dict | None = None) -> dict:
    code, data, out = cli(project, "next", *extra, env=env)
    assert code == 0, out
    return data


def test_oldest_run_first_not_id_order(project, cli):
    create(project, cli, "B", "2026-01-01T00:00:00Z")
    create(project, cli, "A", "2026-01-01T00:05:00Z")
    data = nxt(project, cli)
    assert data["ticket"] == "B"
    assert set(data) == {"ticket", "reason"}


def test_parked_run_is_skipped(project, cli):
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    create(project, cli, "B", "2026-01-01T00:05:00Z")
    park(project, cli, "A")
    assert nxt(project, cli)["ticket"] == "B"


def test_live_claim_by_another_session_is_skipped(project, cli):
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    create(project, cli, "B", "2026-01-01T00:05:00Z")
    claim(project, cli, "A", "other")
    assert nxt(project, cli, "--session", "me")["ticket"] == "B"


def test_own_live_claim_stays_workable(project, cli):
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    claim(project, cli, "A", "me")
    assert nxt(project, cli, "--session", "me")["ticket"] == "A"


def test_expired_claim_is_eligible(project, cli):
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    claim(project, cli, "A", "other")
    assert nxt(project, cli, "--session", "me", env=LATER)["ticket"] == "A"


def test_frozen_ticket_without_run(project, cli):
    freeze(project, cli, "T9")
    data = nxt(project, cli)
    assert data["ticket"] == "T9"
    assert "run create" in data["reason"]


def test_runs_come_before_fresh_tickets(project, cli):
    freeze(project, cli, "A0")
    create(project, cli, "Z", "2026-01-01T00:00:00Z")
    assert nxt(project, cli)["ticket"] == "Z"


def test_frozen_ticket_with_finished_run_is_not_offered(project, cli):
    freeze(project, cli, "T1")
    create(project, cli, "T1", "2026-01-01T00:00:00Z")
    park(project, cli, "T1")
    assert nxt(project, cli)["ticket"] is None


def test_none_names_parked_runs(project, cli):
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    park(project, cli, "A")
    data = nxt(project, cli)
    assert data["ticket"] is None
    assert "parked" in data["reason"] and "A" in data["reason"]


def test_none_on_empty_project(project, cli):
    data = nxt(project, cli)
    assert data == {"ticket": None, "reason": "no workable ticket"}
