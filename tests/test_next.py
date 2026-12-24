"""Tests for `factory next` (ARCHITECTURE.md AD-16): which ticket the loop works on next."""

from __future__ import annotations

from pathlib import Path

from conftest import PLUGIN, RED, git

LATER = {"FACTORY_NOW": "2026-01-01T02:00:00Z"}  # past the default 60-minute lease


def commit_all(project: Path) -> None:
    git(project, "add", "-A")
    git(project, "commit", "-qm", "set up")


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
    (examples / "accept-basic.md").write_text(RED)
    (examples / "reject-basic.md").write_text(RED)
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


def _imported(project, ticket: str, after: str = "") -> None:
    folder = project / ".factory" / "tickets" / ticket
    folder.mkdir(parents=True, exist_ok=True)
    front = f"---\nafter: [{after}]\n---\n" if after else ""
    (folder / "ticket.md").write_text(f"{front}Do {ticket}.\n", encoding="utf-8")


def test_an_imported_ticket_without_examples_is_offered_after_frozen_ones(project, cli):
    _imported(project, "b-imported")
    _imported(project, "c-later", after="b-imported")
    code, data, _ = cli(project, "next")
    assert code == 0 and data["ticket"] == "b-imported", data
    assert "factory begin b-imported" in data["reason"] and "--lane" not in data["reason"]
    lock_dir = project / ".factory" / "tickets" / "a-frozen"
    lock_dir.mkdir(parents=True)
    (lock_dir / "examples.lock").write_text("{}", encoding="utf-8")
    assert cli(project, "next")[1]["ticket"] == "a-frozen"


def test_a_begun_imported_ticket_is_not_offered_again(project, cli):
    _imported(project, "t1")
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    commit_all(project)
    code, data, _ = cli(project, "begin", "t1", "--session", "s1", "--ask", "Do t1.")
    assert code == 0, data
    code, data, _ = cli(project, "next", "--session", "s2")
    assert data["ticket"] is None and "claimed by other live sessions" in data["reason"]


def test_the_next_reason_never_carries_ticket_text(project, cli):
    _imported(project, "t1")
    reason = cli(project, "next")[1]["reason"]
    assert "Do t1." not in reason and "--ask" not in reason


def test_begin_reads_an_imported_ticket_from_disk_without_ask(project, cli):
    _imported(project, "t1")
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    commit_all(project)
    code, data, _ = cli(project, "begin", "t1", "--session", "s1", "--lane", "fast")
    assert (code, data["phase"], data["created_ticket"]) == (0, "build", False), data


def test_begin_without_ask_or_ticket_file_is_refused(project, cli):
    cli(project, "setup")
    code, data, _ = cli(project, "begin", "t9", "--session", "s1")
    assert (code, data["error"]["code"]) == (1, "invalid_ask")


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


# ---- the offer beside an empty backlog (H102) ----

def rule(project: Path, cli) -> None:
    code, _, out = cli(project, "intent", "append", "--type", "decision", "--source", "prompt", "--text", "Dates are written as 24 December.")
    assert code == 0, out


def finish(project: Path, cli, ticket: str, session: str) -> None:
    create(project, cli, ticket, "2026-01-01T00:00:00Z")
    claim(project, cli, ticket, session)
    for phase, extra in (("intake", ()), ("parked", ("--question", "Still wanted?")), ("closed", ())):
        code, _, out = cli(project, "run", "advance", ticket, phase, "--session", session, *extra)
        assert code == 0, out


def test_an_empty_backlog_ends_with_an_offer(project, cli):
    rule(project, cli)
    data = nxt(project, cli)
    assert data["ticket"] is None
    assert "one fresh factory:ahead agent" in data["offer"] and "Begin none of them" in data["offer"]


def test_no_offer_while_a_question_waits_for_the_director(project, cli):
    rule(project, cli)
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    park(project, cli, "A")
    assert "offer" not in nxt(project, cli)


def test_no_offer_while_another_session_works(project, cli):
    rule(project, cli)
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    claim(project, cli, "A", "s-other")
    assert "offer" not in nxt(project, cli, "--session", "s-mine")


def test_a_project_can_turn_the_offer_off(project, cli):
    rule(project, cli)
    (project / ".factory" / "overrides.toml").write_text("[session]\noffer = false\n", encoding="utf-8")
    assert "offer" not in nxt(project, cli)


def test_no_offer_where_nobody_answers(project, cli):
    rule(project, cli)
    assert "offer" not in nxt(project, cli, env={"CLAUDE_CODE_ENTRYPOINT": "sdk-cli"})


def test_an_unattended_session_offers_only_after_work_of_its_own(project, cli):
    """One that a schedule wakes for nothing would spend an agent every hour."""
    rule(project, cli)
    finish(project, cli, "A", "s-night")
    alone = {"FACTORY_UNATTENDED": "1"}
    assert "offer" not in nxt(project, cli, "--session", "s-later", env=alone)
    assert "offer" in nxt(project, cli, "--session", "s-night", env=alone)


def test_the_agent_that_names_what_comes_next_runs_on_the_model_it_was_measured_with():
    head = (PLUGIN / "agents" / "ahead.md").read_text(encoding="utf-8").split("---")[1]
    assert "\nmodel: opus\n" in head and "\neffort: high\n" in head and "\ntools: Read, Grep, Glob, Bash\n" in head
