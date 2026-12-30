"""Only the synced assignment may follow a verified local run onto a new branch."""

import pytest

from conftest import git
from test_first_run import change_and_finish, repository, set_up
from test_queue import ticket


@pytest.mark.parametrize("history", ["correction", "mixed", "reverted"])
def test_corrected_assignment_after_verified_work(cli, tmp_path, history):
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    ticket(project, "t1", "Greeting", "Say hello.")
    source = ticket(project, "t2", "Bag size", "Pack four per bag.")
    imported = project / ".factory/tickets/t2/ticket.md"
    assert cli(project, "queue", "sync")[0] == 0
    git(project, "add", "backlog", ".factory/tickets")
    git(project, "commit", "-qm", "Initial assignments")
    assert cli(project, "begin", "t1", "--session", "s", "--lane", "fast")[0] == 0
    assert change_and_finish(cli, project)["phase"] == "done"
    verified = git(project, "rev-parse", "HEAD")

    if history in {"mixed", "reverted"}:
        app = project / "app.py"
        app.write_text(app.read_text() + "\ncapacity = 100\n")
        git(project, "add", "app.py")
        if history == "reverted":
            git(project, "commit", "-qm", "Unverified change")
            git(project, "revert", "--no-edit", "HEAD")

    ticket(project, "t2", "Bag size", "Pack six per bag.")
    assert cli(project, "queue", "sync")[0] == 0
    assert cli(project, "queue", "sync")[1]["items"] == []
    assert "> Pack six per bag." in imported.read_text()
    git(project, "add", source.relative_to(project).as_posix(), imported.relative_to(project).as_posix())
    git(project, "commit", "-qm", "Correct bag size")
    head = git(project, "rev-parse", "HEAD")
    if history == "reverted":
        assert git(project, "diff", "--name-only", verified, head, "--", "app.py") == ""

    code, result, _ = cli(project, "begin", "t2", "--session", "fresh", "--lane", "fast")
    if history == "correction":
        assert code == 0, result
        assert result["base_sha"] == head
        assert git(project, "branch", "--show-current") == "factory/t2"
    else:
        assert code == 1 and result["error"]["code"] == "queue_base", result
        assert git(project, "branch", "--show-current") == "factory/t1"
        assert git(project, "branch", "--list", "factory/t2") == ""
        assert not (project / ".factory/runs/t2.json").exists()
    assert git(project, "rev-parse", "HEAD") == head
    assert "> Pack six per bag." in imported.read_text()
    assert "Pack four per bag." not in imported.read_text()
