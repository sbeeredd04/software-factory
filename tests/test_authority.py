"""Standing authority (AUTOPILOT-DESIGN 4): grants, the fixed class-I list, and land at merge-ready."""

from __future__ import annotations

from pathlib import Path

from conftest import git
from factory_cli import authority
from test_land import finish, integration, record, start

UNATTENDED = {"FACTORY_UNATTENDED": "1"}


def grant(project: Path, text: str = "[authority]\nmerge_integration = true\n") -> None:
    """The director's own edit of .factory/authority.toml, made outside the agent's session."""
    (project / ".factory" / "authority.toml").write_text(text, encoding="utf-8")


def test_the_default_table_keeps_merge_off_and_the_full_class_i_list(project, cli):
    code, data, _ = cli(project, "authority", "show")
    assert code == 0 and (data["merge_integration"], data["status_writeback"]) == (False, False), data
    assert [entry["id"] for entry in data["irreversible"]] == list(authority.IDS) and data["weakened"] == []


def test_an_override_cannot_shrink_the_class_i_list(project, cli):
    cli(project, "setup")
    overrides = project / ".factory" / "overrides.toml"
    overrides.write_text(overrides.read_text() + "\n[authority]\nirreversible = []\n")
    data = cli(project, "authority", "show")[1]
    assert len(data["irreversible"]) == len(authority.IDS) and "deploy" in data["weakened"]
    assert cli(project, "authority", "check", "deploy")[1]["allowed"] is False


def test_merge_is_allowed_attended_and_refused_unattended_by_default(project, cli):
    assert cli(project, "authority", "check", "merge-integration")[1]["allowed"] is True
    data = cli(project, "authority", "check", "merge-integration", env=UNATTENDED)[1]
    assert (data["class"], data["allowed"]) == ("M", False)


def test_spend_above_the_cap_is_class_i(project, cli):
    assert cli(project, "authority", "check", "spend", "--usd", "5")[1]["allowed"] is True
    data = cli(project, "authority", "check", "spend", "--usd", "20")[1]
    assert (data["class"], data["allowed"]) == ("I", False)


def test_class_i_patterns_flag_planted_text_and_pass_plain_work():
    assert "deploy" in authority.irreversible_hits("Deploy the release to production tonight.")
    assert "force-push" in authority.irreversible_hits("Then force-push the branch.")
    assert "delete-data" in authority.irreversible_hits("Drop table users and start over.")
    assert authority.irreversible_hits("Fix the typo in the README heading.") == []


def test_unattended_land_without_the_grant_stops_at_merge_ready(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    tip = git(project, "rev-parse", "HEAD")
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", env=UNATTENDED)
    assert code == 0 and (data["landed"], data["merge_ready"], data["phase"]) == (False, True, "integrate"), data
    assert git(project, "rev-parse", "HEAD") == tip
    assert record(project, "t1")["claim"] is None
    nxt = cli(project, "next", env=UNATTENDED)[1]
    assert nxt["ticket"] is None and "merge-ready" in nxt["reason"]


def test_with_the_grant_the_merge_ready_run_is_offered_but_lands_only_remotely(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    cli(lane, "land", "t1", "--session", "t1", env=UNATTENDED)
    grant(project)
    assert cli(project, "next", env=UNATTENDED)[1]["ticket"] == "t1"
    cli(lane, "run", "claim", "t1", "--session", "t1")
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", env=UNATTENDED)
    assert code == 0 and (data["landed"], data["merge_ready"]) == (False, True), data  # no remote
