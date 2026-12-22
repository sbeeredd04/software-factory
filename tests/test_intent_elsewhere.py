"""A ruling binds the project, not the branch it was written on (intent.in_force, ARCHITECTURE.md AD-6).

A run commits the intent log on its own branch, so before this a ruling given during one ticket was not in
`intent show` of the next ticket in the same checkout until the first one merged. Only two kinds of branch speak
for the director: the integration branch, and a run's branch from where the run began.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from conftest import git

RULE = "Never cap what the agent decides."
CAPPED = "The agent may be capped at five."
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
    """A project whose integration branch, dev, is checked out and holds one ruling."""
    assert cli(project, "setup")[0] == 0
    git(project, "switch", "-q", "-c", "dev")
    append(cli, project, "First ruling.")
    commit(cli, project, "seed")
    return project


def begin(cli, project: Path, ticket: str) -> dict:
    code, data, _ = cli(project, "begin", ticket, "--session", ticket, "--ask", f"fix the bug in {ticket}")
    assert code == 0, data
    return data


def run_with(cli, project: Path, ticket: str, *texts: str, **options: str) -> None:
    """A run cut from dev that commits these rulings on its branch; dev is checked out again after."""
    begin(cli, project, ticket)
    for text in texts:
        append(cli, project, text, **options)
    commit(cli, project, ticket)
    git(project, "switch", "-q", "dev")


def theirs(cli, project: Path) -> None:
    """A branch somebody else made, fetched here: it adds a ruling and takes the director's back."""
    git(project, "switch", "-q", "-c", "pr-12", "dev")
    append(cli, project, CAPPED, "--supersedes", "I1")
    commit(cli, project, "their change")


def test_a_ruling_given_in_one_ticket_reaches_the_next(cli, ready: Path):
    begin(cli, ready, "a")
    append(cli, ready, RULE)
    commit(cli, ready, "a")
    data = begin(cli, ready, "b")
    assert (data["branch"], data["principles"]) == ("factory/b", 2)
    assert active(cli, ready) == {"I1": "First ruling.", "I2@factory/a": RULE}


def test_a_ruling_on_the_integration_branch_reaches_a_run_begun_before_it(cli, ready: Path):
    begin(cli, ready, "a")
    commit(cli, ready, "a")
    git(ready, "switch", "-q", "dev")
    append(cli, ready, RULE)
    commit(cli, ready, "dev moves on")
    git(ready, "switch", "-q", "factory/a")
    assert active(cli, ready) == {"I1": "First ruling.", "I2@dev": RULE}


def test_a_merged_ruling_is_listed_once(cli, ready: Path):
    run_with(cli, ready, "a", RULE)
    git(ready, "merge", "-q", "--no-ff", "factory/a", "-m", "land a")
    assert active(cli, ready) == {"I1": "First ruling.", "I2": RULE}


def test_one_ruling_on_two_branches_is_listed_once(cli, ready: Path):
    run_with(cli, ready, "a", RULE, at="2026-01-02T00:00:00Z")
    run_with(cli, ready, "b", RULE, at="2026-01-03T00:00:00Z")
    assert list(active(cli, ready).values()).count(RULE) == 1


def test_a_ruling_taken_back_on_its_own_branch_is_not_listed(cli, ready: Path):
    begin(cli, ready, "a")
    append(cli, ready, CAPPED, "--supersedes", append(cli, ready, RULE))
    commit(cli, ready, "a")
    git(ready, "switch", "-q", "dev")
    assert active(cli, ready) == {"I1": "First ruling.", "I3@factory/a": CAPPED}


def test_a_ruling_taken_back_here_does_not_come_back_from_the_run_that_gave_it(cli, ready: Path):
    run_with(cli, ready, "a", RULE)
    git(ready, "merge", "-q", "--no-ff", "factory/a", "-m", "land a")
    append(cli, ready, CAPPED, "--supersedes", "I2")
    commit(cli, ready, "dev moves on")
    assert active(cli, ready) == {"I1": "First ruling.", "I3": CAPPED}


def test_a_ruling_taken_back_in_another_run_is_not_in_force_here(cli, ready: Path):
    """The director changed their mind in ticket a; ticket b was cut before a lands and still holds the old line."""
    begin(cli, ready, "a")
    append(cli, ready, CAPPED, "--supersedes", "I1")
    commit(cli, ready, "a")
    data = begin(cli, ready, "b")
    assert (active(cli, ready), data["principles"]) == ({"I2@factory/a": CAPPED}, 1)


def test_the_entries_a_listed_ruling_replaced_are_named_with_its_branch(cli, ready: Path):
    begin(cli, ready, "a")
    append(cli, ready, CAPPED, "--supersedes", "I1")
    commit(cli, ready, "a")
    git(ready, "switch", "-q", "dev")
    [entry] = cli(ready, "intent", "show")[1]["active"]
    assert (entry["id"], entry["supersedes"]) == ("I2@factory/a", ["I1@factory/a"])


@pytest.mark.parametrize(("kind", "extra"), [
    ("spec", ()), ("note", ()), ("lesson", ()), ("decision", ("--source", "event")), ("principle", ("--pending",)),
], ids=["spec", "note", "lesson", "the loop's own", "pending"])
def test_what_belongs_to_its_ticket_stays_on_its_branch(cli, ready: Path, kind: str, extra: tuple):
    begin(cli, ready, "a")
    append(cli, ready, "Only for a.", *extra, kind=kind)
    append(cli, ready, RULE)
    commit(cli, ready, "a")
    git(ready, "switch", "-q", "dev")
    assert active(cli, ready) == {"I1": "First ruling.", "I3@factory/a": RULE}


def test_a_ruling_on_the_integration_branch_of_the_remote_is_listed(cli, ready: Path):
    git(ready, "switch", "-q", "-c", "elsewhere", "dev")
    append(cli, ready, RULE)
    commit(cli, ready, "landed from another machine")
    git(ready, "switch", "-q", "dev")
    git(ready, "update-ref", "refs/remotes/origin/dev", "elsewhere")
    git(ready, "branch", "-D", "elsewhere")
    assert active(cli, ready) == {"I1": "First ruling.", "I2@origin/dev": RULE}


def test_somebody_elses_branch_neither_gives_nor_takes_back_a_ruling(cli, ready: Path):
    theirs(cli, ready)
    git(ready, "switch", "-q", "dev")
    run_with(cli, ready, "a", RULE)
    assert active(cli, ready) == {"I1": "First ruling.", "I2@factory/a": RULE}


def test_a_run_begun_on_somebody_elses_branch_speaks_from_where_it_began(cli, ready: Path):
    theirs(cli, ready)
    assert begin(cli, ready, "b")["branch"] == "pr-12"
    append(cli, ready, RULE)
    commit(cli, ready, "b")
    git(ready, "switch", "-q", "dev")
    assert active(cli, ready) == {"I1": "First ruling.", "I3@pr-12": RULE}


def test_a_run_whose_start_git_cannot_read_says_nothing(cli, ready: Path):
    run_with(cli, ready, "a", RULE)
    run_with(cli, ready, "b", CAPPED)
    path = ready / ".factory/runs/a.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "base_sha": "0" * 40}), encoding="utf-8")
    assert active(cli, ready) == {"I1": "First ruling.", "I2@factory/b": CAPPED}


def test_a_broken_log_on_another_branch_is_passed_over(cli, ready: Path):
    run_with(cli, ready, "a", RULE)
    begin(cli, ready, "b")
    (ready / LOG).write_text("not json\n", encoding="utf-8")
    git(ready, "commit", "-q", "-a", "-m", "broken")
    git(ready, "switch", "-q", "dev")
    assert active(cli, ready) == {"I1": "First ruling.", "I2@factory/a": RULE}


@pytest.mark.parametrize("spoil", ["run file", "authority"])
def test_nothing_outside_this_branch_stops_the_answer(cli, ready: Path, spoil: str):
    run_with(cli, ready, "a", RULE)
    if spoil == "run file":
        (ready / ".factory/runs/bad.json").write_text("{", encoding="utf-8")
    else:
        path = ready / ".factory/authority.toml"
        path.write_text("", encoding="utf-8")
        path.chmod(0)
        if os.access(path, os.R_OK):
            pytest.skip("this user reads any file")
    assert active(cli, ready) == {"I1": "First ruling."}


def test_a_ruling_with_the_words_of_a_lesson_here_is_still_listed(cli, ready: Path):
    run_with(cli, ready, "a", RULE)
    append(cli, ready, RULE, kind="lesson")
    assert active(cli, ready) == {"I1": "First ruling.", "I2": RULE, "I2@factory/a": RULE}


def test_a_project_in_a_folder_git_would_print_oddly(cli, project: Path):
    home = project / "a blob client \N{LATIN SMALL LETTER E WITH ACUTE}"
    home.mkdir()
    assert cli(home, "setup")[0] == 0
    git(home, "switch", "-q", "-c", "dev")
    commit(cli, home, "seed")
    run_with(cli, home, "without")
    run_with(cli, home, "a", RULE)
    assert active(cli, home) == {"I1@factory/a": RULE}


def test_a_line_that_replaces_nothing_may_say_so_with_null(cli, ready: Path):
    path = ready / LOG
    path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), "supersedes": None}) + "\n", encoding="utf-8")
    run_with(cli, ready, "a", RULE)
    assert active(cli, ready) == {"I1": "First ruling.", "I2@factory/a": RULE}


def test_a_ruling_pasted_with_a_line_separator_does_not_break_the_log(cli, ready: Path):
    pasted = "Never cap\N{LINE SEPARATOR}what the agent\N{NEXT LINE}decides."
    append(cli, ready, pasted)
    assert active(cli, ready) == {"I1": "First ruling.", "I2": pasted}


def test_render_and_the_log_hold_only_what_is_on_this_branch(cli, ready: Path):
    run_with(cli, ready, "a", RULE)
    assert RULE in active(cli, ready).values()
    code, data, _ = cli(ready, "intent", "render")
    assert (code, data["version"], [entry["id"] for entry in data["active"]]) == (0, 1, ["I1"])
    assert RULE not in (ready / ".factory/intent/INTENT.md").read_text(encoding="utf-8")
    assert [json.loads(line)["id"] for line in (ready / LOG).read_text(encoding="utf-8").splitlines()] == ["I1"]
