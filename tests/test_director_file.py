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
    assert cli(project, "status")[1]["unattended"] is True
    assert cli(project, "authority", "check", "merge-integration")[1]["allowed"] is False
    assert cli(project, "authority", "check", "status-writeback")[1]["allowed"] is False


def test_a_malformed_grants_file_leaves_the_integration_branch_unknown(cli, project):
    cli(project, "setup")
    grant(project, BROKEN)
    git(project, "checkout", "-q", "-b", "feature")
    assert guard(cli, project, "git commit -m x") is not None  # every rule applies as if on it


def test_doctor_reports_a_malformed_grants_file(cli, project):
    cli(project, "setup")
    grant(project, BROKEN)
    faults = cli(project, "doctor")[1]["faults"]
    assert [f for f in faults if f["code"] == "corrupt_grants" and f["path"] == ".factory/authority.toml"], faults
