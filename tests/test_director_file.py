"""The director's grants file when it is broken or bypassed (AUTOPILOT-DESIGN 4)."""

from __future__ import annotations

from conftest import git
from test_authority import grant
from test_authority_grants import guard

BROKEN = "[authority]\nmerge_integration = true\n[authority\n"


def test_a_malformed_grants_file_does_not_break_commands(cli, project):
    cli(project, "setup")
    grant(project, BROKEN)
    for argv in (("next",), ("config", "show"), ("authority", "show"), ("run", "list")):
        code, data, _ = cli(project, *argv)
        assert code == 0, (argv, data)


def test_a_malformed_grants_file_means_no_grants_and_unattended(cli, project):
    cli(project, "setup")
    grant(project, BROKEN)
    data = cli(project, "status")[1]
    assert data["unattended"] is True
    assert "authority.toml cannot be read" in data["line"]  # a person at the keyboard would not know why it asks nothing
    assert cli(project, "authority", "check", "merge-integration")[1]["allowed"] is False
    assert cli(project, "authority", "check", "status-writeback")[1]["allowed"] is False


def test_a_malformed_grants_file_leaves_the_integration_branch_unknown(cli, project):
    cli(project, "setup")
    grant(project, BROKEN)
    git(project, "checkout", "-q", "-b", "feature")
    assert guard(cli, project, "git commit -m x") is not None  # every rule applies as if on it


def set_branch_in_overrides(cli, project, branch: str = "trunk") -> None:
    cli(project, "setup")
    overrides = project / ".factory" / "overrides.toml"
    overrides.write_text(overrides.read_text() + f"\n[run]\nintegration_branch = \"{branch}\"\n")


def test_doctor_warns_when_overrides_name_the_integration_branch(cli, project):
    set_branch_in_overrides(cli, project)
    faults = cli(project, "doctor")[1]["faults"]
    assert [f for f in faults if f["code"] == "ignored_override" and "trunk" in f["message"]], faults


def test_land_refuses_instead_of_using_the_default_branch(cli, project):
    set_branch_in_overrides(cli, project)
    code, data, _ = cli(project, "land", "t1", "--session", "s1")
    assert (code, data["error"]["code"]) == (1, "integration_branch_ignored"), data
    assert "trunk" in data["error"]["message"] and "authority.toml" in data["error"]["message"]


def test_the_director_setting_the_branch_silences_the_warning(cli, project):
    set_branch_in_overrides(cli, project)
    grant(project, '[run]\nintegration_branch = "dev"\n')
    faults = cli(project, "doctor")[1]["faults"]
    assert not [f for f in faults if f["code"] == "ignored_override"]


def test_doctor_reports_a_malformed_grants_file(cli, project):
    cli(project, "setup")
    grant(project, BROKEN)
    faults = cli(project, "doctor")[1]["faults"]
    assert [f for f in faults if f["code"] == "corrupt_grants" and f["path"] == ".factory/authority.toml"], faults
