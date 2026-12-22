"""A ruling binds the project, not the branch it was written on (intent.in_force, ARCHITECTURE.md AD-6).

A run commits the intent log on its own branch, so before this a ruling given during one ticket was not in
`intent show` of the next ticket in the same checkout until the first one merged.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import git

RULE = "Never cap what the agent decides."
LOG = ".factory/intent/log.jsonl"


def append(cli, project: Path, text: str, *extra: str, at: str = "2026-01-01T00:00:00Z", kind: str = "principle") -> str:
    code, data, _ = cli(project, "intent", "append", "--type", kind, "--text", text, *extra, env={"FACTORY_NOW": at})
    assert code == 0, data
    return data["id"]


def commit(cli, project: Path, message: str) -> None:
    cli(project, "intent", "render")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", message)


def active(cli, project: Path) -> dict[str, str]:
    code, data, _ = cli(project, "intent", "show")
    assert code == 0, data
    return {entry["id"]: entry["text"] for entry in data["active"]}


@pytest.fixture
def ready(cli, project: Path) -> Path:
    """A project whose main branch holds one ruling."""
    assert cli(project, "setup")[0] == 0
    append(cli, project, "First ruling.")
    commit(cli, project, "seed")
    return project


def on_branch(cli, project: Path, name: str, *texts: str, **options: str) -> None:
    """Commit texts as rulings on a new branch cut from main, and go back to main."""
    git(project, "switch", "-q", "-c", name, "main")
    for text in texts:
        append(cli, project, text, **options)
    commit(cli, project, name)
    git(project, "switch", "-q", "main")


def test_a_ruling_given_in_one_ticket_reaches_the_next(cli, ready: Path):
    assert cli(ready, "begin", "a", "--session", "s1", "--ask", "fix the bug in x")[0] == 0
    append(cli, ready, RULE)
    commit(cli, ready, "a")
    code, data, _ = cli(ready, "begin", "b", "--session", "s2", "--ask", "fix the bug in y")
    assert (code, data["branch"], data["principles"]) == (0, "factory/b", 2)
    assert active(cli, ready) == {"I1": "First ruling.", "I2@factory/a": RULE}


def test_a_merged_ruling_is_listed_once(cli, ready: Path):
    on_branch(cli, ready, "factory/a", RULE)
    git(ready, "merge", "-q", "--no-ff", "factory/a", "-m", "land a")
    assert active(cli, ready) == {"I1": "First ruling.", "I2": RULE}


def test_one_ruling_on_two_branches_is_listed_once(cli, ready: Path):
    on_branch(cli, ready, "factory/a", RULE, at="2026-01-02T00:00:00Z")
    on_branch(cli, ready, "factory/b", RULE, at="2026-01-03T00:00:00Z")
    assert list(active(cli, ready).values()).count(RULE) == 1


def test_a_ruling_taken_back_on_its_own_branch_is_not_listed(cli, ready: Path):
    git(ready, "switch", "-q", "-c", "factory/a")
    old = append(cli, ready, RULE)
    append(cli, ready, "The agent may be capped at five.", "--supersedes", old)
    commit(cli, ready, "a")
    git(ready, "switch", "-q", "main")
    assert list(active(cli, ready).values()) == ["First ruling.", "The agent may be capped at five."]


def test_a_ruling_taken_back_here_does_not_come_back_from_an_old_branch(cli, ready: Path):
    git(ready, "branch", "factory/old")
    append(cli, ready, "Second ruling.", "--supersedes", "I1")
    commit(cli, ready, "main moves on")
    assert active(cli, ready) == {"I2": "Second ruling."}


def test_a_ruling_taken_back_on_another_branch_does_not_come_back_from_an_old_one(cli, ready: Path):
    on_branch(cli, ready, "factory/old", RULE)
    git(ready, "switch", "-q", "-c", "factory/new", "factory/old")
    append(cli, ready, "The agent may be capped at five.", "--supersedes", "I2")
    commit(cli, ready, "new")
    git(ready, "switch", "-q", "main")
    assert RULE not in active(cli, ready).values()


@pytest.mark.parametrize(("kind", "extra"), [
    ("spec", ()), ("note", ()), ("lesson", ()), ("decision", ("--source", "event")), ("principle", ("--pending",)),
], ids=["spec", "note", "lesson", "the loop's own", "pending"])
def test_what_belongs_to_its_ticket_stays_on_its_branch(cli, ready: Path, kind: str, extra: tuple):
    git(ready, "switch", "-q", "-c", "factory/a")
    append(cli, ready, "Only for a.", *extra, kind=kind)
    commit(cli, ready, "a")
    git(ready, "switch", "-q", "main")
    assert active(cli, ready) == {"I1": "First ruling."}


def test_a_ruling_on_the_integration_branch_of_the_remote_is_listed(cli, ready: Path, tmp_path: Path):
    on_branch(cli, ready, "elsewhere", RULE)
    into = cli(ready, "config", "get", "run.integration_branch")[1]
    branch = into["value"] if isinstance(into, dict) and "value" in into else into
    git(ready, "update-ref", f"refs/remotes/origin/{branch}", "elsewhere")
    git(ready, "branch", "-D", "elsewhere")
    assert active(cli, ready) == {"I1": "First ruling.", f"I2@origin/{branch}": RULE}


def test_a_broken_log_on_another_branch_is_passed_over(cli, ready: Path):
    git(ready, "switch", "-q", "-c", "factory/broken")
    (ready / LOG).write_text("not json\n", encoding="utf-8")
    git(ready, "commit", "-q", "-a", "-m", "broken")
    git(ready, "switch", "-q", "main")
    assert active(cli, ready) == {"I1": "First ruling."}


def test_render_and_the_log_hold_only_what_is_on_this_branch(cli, ready: Path):
    on_branch(cli, ready, "factory/a", RULE)
    code, data, _ = cli(ready, "intent", "render")
    assert (code, data["version"], [entry["id"] for entry in data["active"]]) == (0, 1, ["I1"])
    assert RULE not in (ready / ".factory/intent/INTENT.md").read_text(encoding="utf-8")
    assert [json.loads(line)["id"] for line in (ready / LOG).read_text(encoding="utf-8").splitlines()] == ["I1"]
