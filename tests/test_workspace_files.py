"""Workspace inspection should tell a developer what a fresh checkout might miss."""
import json
import os
import shlex
import shutil

from conftest import git


def inspect(cli, project):
    code, row, _ = cli(project, "status", "--files")
    assert code == 0 and row["git"] == "available", row
    return row


def test_no_setup_no_changes_and_no_hook_side_effects(cli, project):
    assert inspect(cli, project)["files"] == {}
    assert cli(project, "status", "--hook", "--files", stdin="{}")[0] == 2
    assert "files" not in cli(project, "status")[1]
    assert not (project / ".factory").exists()
    assert not git(project, "status", "--porcelain")


def test_setup_and_first_ticket_are_separate_from_the_host_install(cli, project):
    skills = project / ".agents/skills"
    for name in ("sstack", "sstack-starting-point", "unrelated", "sstackish"):
        folder = skills / name
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text("Private host text")
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert cli(project, "begin", "ride", "--session", "worker", "--ask", "Private ticket text")[0] == 0
    index = project / ".git/index"
    before = index.read_bytes()
    row = inspect(cli, project)
    assert index.read_bytes() == before
    assert row["state_root"] == ".factory" and not row["linked"]
    assert row["files"][".factory/installed.json"] == {"indexed": 1}
    assert row["files"][".agents/skills/sstack*/SKILL.md"] == {"untracked": 2}
    assert row["files"][".factory/tickets/"]["untracked"] >= 1
    assert row["files"][".factory/runs/"]["ignored"] >= 1
    assert "Private" not in json.dumps(row) and "ride" not in json.dumps(row["attention"])
    assert any("request" in msg for msg in row["attention"])
    assert any("skill" in msg for msg in row["attention"])


def test_lane_reads_shared_records_and_its_own_handoffs(cli, project, tmp_path):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    lane = tmp_path / "other tree"
    git(project, "worktree", "add", "-qb", "factory/expense", str(lane))
    assert cli(lane, "begin", "expense", "--session", "worker", "--ask", "Protect existing rates")[0] == 0
    for root, names in ((lane, ["one"]), (project, ["two", "three"])):
        folder = root / "sstack-handoffs"
        folder.mkdir()
        for name in names:
            (folder / (name + ".json")).write_text("unreviewed")
    row = inspect(cli, lane)
    assert row["linked"] and (lane / row["state_root"]).resolve() == project / ".factory"
    assert row["files"][".factory/tickets/"]["untracked"] >= 1
    assert row["files"]["sstack-handoffs/"] == {"untracked": 1}
    assert inspect(cli, project)["files"]["sstack-handoffs/"] == {"untracked": 2}
    assert not (lane / ".factory/tickets/expense").exists()


def test_ignored_project_and_force_added_runtime_are_visible(cli, project):
    app = project / "service"
    app.mkdir()
    (project / ".gitignore").write_text("service/.factory/\n")
    assert cli(app, "setup", "--portable")[0] == 0
    assert cli(project, "setup", "--portable")[0] == 0
    git(project, "add", "-f", "--", ".factory/installed.json")
    row = inspect(cli, app)
    assert row["files"][".factory/installed.json"] == {"ignored": 1}
    assert any("ignored" in msg for msg in row["attention"])
    assert not any("skill" in msg for msg in row["attention"])
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert cli(project, "begin", "ride", "--session", "worker", "--ask", "Test the new fare")[0] == 0
    git(project, "add", "-f", "--", ".factory/runs/ride.json")
    row = inspect(cli, project)
    assert row["files"][".factory/runs/"]["indexed"] == 1
    assert any("runtime" in msg for msg in row["attention"])


def test_no_repository_cannot_confirm_git_visibility(cli, tmp_path):
    code, row, _ = cli(tmp_path, "status", "--files")
    assert code == 0 and row["git"] == "unavailable" and row["files"] == {}
    assert row["attention"] and not (tmp_path / ".factory").exists()


def test_git_warning_discards_partial_inventory(cli, project, tmp_path):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    stub = tmp_path / "git"
    stub.write_text(
        "#!/bin/sh\n"
        "case \" $* \" in *' --ignored '*) echo 'warning: cannot read private-ticket' >&2;; esac\n"
        f"exec {shlex.quote(shutil.which('git'))} \"$@\"\n"
    )
    stub.chmod(0o755)
    code, row, output = cli(project, "status", "--files", env={"PATH": str(tmp_path) + os.pathsep + os.environ["PATH"]})
    assert code == 0 and row["git"] == "unavailable" and row["files"] == {}
    assert row["attention"] and "private-ticket" not in output
