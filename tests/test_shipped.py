"""What counts as shipped where no run record says so: a clone has the history and the tree, never the records."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import PLUGIN, git
from test_land import TIMEOUT, finish, integration, land, results, start


def landed_ticket(cli, project: Path, how: str = "land") -> None:
    """t1 holds value.txt at "new", by a frozen example. Landed by the kernel, or squashed by hand with no word of t1."""
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    if how == "land":
        assert land(cli, lane, "t1")[1]["phase"] == "done"
    else:
        git(project, "merge", "-q", "--squash", "factory/t1")
        git(project, "commit", "-q", "-m", "feat: the new value")
    git(project, "add", ".factory/tickets")
    git(project, "commit", "-q", "-m", "chore: record ticket t1")


def clone(project: Path) -> Path:
    """What a teammate has: the branch and its tree, no run record."""
    there = project.parent / "clone"
    git(project.parent, "clone", "-q", "-b", "dev", str(project), str(there))
    git(there, "config", "user.email", "test@example.com")
    git(there, "config", "user.name", "Test")
    return there


def change(cli, where: Path, ticket: str, value: str) -> dict:
    """A fast run that sets value.txt, with a test of its own, verified."""
    code, data, _ = cli(where, "begin", ticket, "--session", "c", "--ask", f"Fix the value to {value}.", "--lane", "fast")
    assert code == 0, data
    (where / "value.txt").write_text(f"{value}\n", encoding="utf-8")
    (where / "test_value.py").write_text(
        f"from pathlib import Path\n\n\ndef test_value():\n    assert Path('value.txt').read_text() == '{value}\\n'\n", encoding="utf-8")
    git(where, "add", "-A")
    git(where, "commit", "-q", "-m", f"fix: the value is {value}")
    code, data, _ = cli(where, "verify", ticket, "--session", "c", *TIMEOUT)
    assert code == 0, data
    return data


@pytest.mark.parametrize("how", ["land", "squash"])
def test_a_clone_fails_a_change_that_breaks_an_example_of_landed_work(cli, project: Path, how: str):
    """An example that holds without the change must hold with it, whoever built its ticket and however it was merged."""
    landed_ticket(cli, project, how)
    data = change(cli, clone(project), "t9", "other")
    assert (data["verdict"], results(data["evidence"])["regress t1/examples/accept-it.sh"]) == ("fail", "fail")


def test_a_frozen_ticket_that_nobody_built_stops_no_other_run(cli, project: Path):
    """The usual backlog: its example is red with and without the change, so it proves nothing and is not reported."""
    integration(cli, project)
    waiting = start(cli, project, "t1", "test -f never.txt")
    data = change(cli, project, "t9", "other")
    assert (data["verdict"], results(data["evidence"])["regress t1/examples/accept-it.sh"]) == ("pass", "skipped")
    assert data["inconclusive"] == [] and waiting.is_dir()


def test_a_weakened_example_of_any_frozen_ticket_is_a_refusal(cli, project: Path):
    """A clone cannot pass by editing the example of work it has no record of."""
    landed_ticket(cli, project, "squash")
    there = clone(project)
    (there / ".factory/tickets/t1/examples/accept-it.sh").write_text("# run: true\n", encoding="utf-8")
    data = change(cli, there, "t9", "other")
    assert (data["verdict"], results(data["evidence"])["regress-lock"]) == ("fail", "fail")


def test_regress_in_a_clone_runs_what_the_history_says_landed(cli, project: Path):
    landed_ticket(cli, project)
    there = clone(project)
    code, data, _ = cli(there, "regress")
    assert (code, data["active"], data["cases"], data.get("note")) == (0, ["t1"], 1, None)
    (there / "value.txt").write_text("old\n", encoding="utf-8")
    assert cli(there, "regress")[1]["error"]["code"] == "regression"


def test_regress_says_what_it_could_not_tell(cli, project: Path):
    """A squash by hand leaves no word of the ticket: regress does not guess, it names the ticket it did not run."""
    landed_ticket(cli, project, "squash")
    code, data, _ = cli(clone(project), "regress")
    assert (code, data["active"], data["pending"]) == (0, [], ["t1"])
    assert "not checked: t1" in data["note"]


def test_next_in_a_clone_hands_out_no_landed_ticket(cli, project: Path):
    """Landed work is done for everyone who has the branch: it is not offered again, and what comes after it is."""
    landed_ticket(cli, project)
    later = project / ".factory" / "tickets" / "t2"
    later.mkdir()
    (later / "ticket.md").write_text("---\nkind: feature\nafter: [t1]\n---\n\nThe next step.\n", encoding="utf-8")
    git(project, "add", ".factory/tickets")
    git(project, "commit", "-q", "-m", "chore: ticket t2")
    there = clone(project)
    assert cli(there, "next", "--session", "c")[1]["ticket"] == "t2"
    (there / ".factory/tickets/t2/ticket.md").unlink()
    picked = cli(there, "next", "--session", "c")[1]
    assert picked["ticket"] is None and "landed already" in picked["reason"] and "t1" in picked["reason"]


def test_next_still_hands_out_a_frozen_ticket_that_did_not_land(cli, project: Path):
    landed_ticket(cli, project, "squash")
    assert cli(clone(project), "next", "--session", "c")[1]["ticket"] == "t1"


@pytest.mark.parametrize("message, found", [
    ("Merge factory/t1 (t1) into dev", True),
    ("t1: feat: the new value (#7)", True),  # the pull request's title, as a squash keeps it
    ("Merge pull request #7 from someone/factory/t1\n\nt1: feat: the new value", True),
    ("t1: a note that is no pull request", False),
    ("Revert \"Merge factory/t1 (t1) into dev\"", False),
    ("Merge factory/t10 (t10) into dev", False),
])
def test_a_landing_is_known_by_the_words_it_leaves_in_the_history(project: Path, message: str, found: bool):
    from factory_cli import regress
    from factory_cli.common import Context

    git(project, "commit", "-q", "--allow-empty", "-m", message)
    assert bool(regress.landed(Context(project=project, plugin_root=PLUGIN), ["t1"])) is found


def test_a_landing_passes_an_example_that_was_red_before_the_merge(cli, project: Path):
    """A frozen ticket whose work is elsewhere is no reason to stop the landing of another; the example of this one is."""
    integration(cli, project)
    start(cli, project, "t1", "test -f never.txt")
    lane = start(cli, project, "t2", "grep -qx 2 a.txt")
    finish(cli, lane, "t2", {"a.txt": "2\n"})
    code, data = land(cli, lane, "t2")
    assert (code, data["landed"]) == (0, True), data
    assert results(data["evidence"])["regress t1/examples/accept-it.sh"] == "skipped"
    assert results(data["evidence"])["regress t2/examples/accept-it.sh"] == "pass"
