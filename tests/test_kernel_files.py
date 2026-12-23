"""The files that the kernel writes itself are nobody's change: its state under .factory/, and the status line that it
writes into a backlog file on the director's grant."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import git
from test_stop_continue import ALONE, HOST, QUESTION, own, stop
from test_lean import TICKET, setup_committed
from test_tier import write_lines

STATE = ".factory/queue/state.json"


@pytest.mark.parametrize("held", ["untracked", "tracked"])
def test_a_long_queue_does_not_raise_the_tier_nor_let_an_unattended_turn_end_on_a_question(cli, project: Path, held: str):
    """A project from before set-up ignored queue/: 30 tickets in the queue made a small change tier high."""
    setup_committed(cli, project)
    (project / ".factory" / ".gitignore").write_text("runs/\ncache/\nautopilot/\n", encoding="utf-8")
    write_lines(project / STATE, 3)
    git(project, "add", ".factory/.gitignore", *([STATE] if held == "tracked" else []))
    git(project, "commit", "-q", "-m", "an older set-up")
    own(cli, project)
    write_lines(project / STATE, 700)
    write_lines(project / ".factory" / "features.json", 700)
    data = cli(project, "tier", TICKET)[1]
    assert (data["tier"], data["reasons"]) == ("low", ["0 lines changed in 0 files, at most tier.medium_lines 150"])
    assert stop(cli, project, QUESTION, env=ALONE, host=HOST)["decision"] == "block"


def test_set_up_has_git_ignore_the_queue_also_in_an_older_project(cli, project: Path):
    setup_committed(cli, project)
    (project / ".factory" / ".gitignore").write_text("runs/\ncache/\nautopilot/\nmine/\n", encoding="utf-8")
    assert cli(project, "setup")[0] == 0
    write_lines(project / STATE, 3)
    assert ".factory/queue" not in git(project, "status", "--short", "--untracked-files=all")
