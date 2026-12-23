"""The text a sealed run gives the director (say.py): what was checked, what was not, one numbered list, where the work is."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import git, run_cli
from factory_cli import say
from test_first_run import APP, TEST, begin, repository, set_up
from test_land import finish, integration, start
from test_overturned import write
from test_quick_suite import seconds

CHECKED = "Checked: a test fails without the change and passes with it; the whole test suite passes."
BYE = {"app.py": APP + "\n\ndef part(name):\n    return 'bye ' + name\n",
       "test_bye.py": "from app import part\n\n\ndef test_part():\n    assert part('a') == 'bye a'\n"}
HELLO = {"app.py": APP.replace("hi ", "hello "), "test_app.py": TEST % "hello"}


@pytest.fixture
def desk(cli, tmp_path: Path) -> Path:
    """A project set up as factory:setup does it, with a run open on it."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    return project


def sealed(cli, project: Path, files: dict[str, str], *choices: str) -> dict:
    """The report of a run that made this change and these choices."""
    write(project, files)
    code, data = cli(project, "verify", "t1", "--session", "s")[:2]
    assert (code, data["verdict"]) == (0, "pass"), data["brief"]
    if choices:
        code, data, _ = run_cli(project, "assume", "t1", "--session", "s", stdin="".join(f"- {choice}\n" for choice in choices))
        assert code == 0, data
    code, data = cli(project, "seal", "t1", "--session", "s")[:2]
    assert code == 0, data
    return data["report"]


def test_the_text_is_ready_to_be_said(cli, desk: Path):
    said = sealed(cli, desk, BYE, "Assumed (product call): the greeting has no comma, because the old one had none", "guests are greeted too")["say"]
    assert said.split("\n") == [
        CHECKED, say.LIST, "1. the greeting has no comma, because the old one had none", "2. guests are greeted too",
        "The work is on branch factory/t1, not merged into main."]


def test_a_run_that_decided_nothing_alone_has_no_list(cli, desk: Path):
    assert sealed(cli, desk, BYE)["say"].split("\n") == [CHECKED, "The work is on branch factory/t1, not merged into main."]


def test_an_earlier_test_that_no_longer_holds_is_called_one(cli, desk: Path):
    assert sealed(cli, desk, HELLO)["say"].split("\n")[1:3] == [say.LIST, "1. the earlier test test_greet no longer holds (test_app.py)"]


def test_what_did_not_run_is_named(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    write(project, {"test_slow.py": "import time\n\n\ndef test_slow():\n    time.sleep(30)\n"})
    set_up(cli, project)
    seconds(project, 2)
    git(project, "commit", "-qam", "chore: a short limit")
    assert begin(cli, project)[0] == 0
    assert sealed(cli, project, BYE)["say"].split("\n")[:2] == [
        "Checked: a test fails without the change and passes with it; the tests related to it pass.",
        "Not checked: the whole test suite, which does not end within 2 s."]


def test_a_change_without_a_test_says_so(cli, desk: Path):
    assert "No test covers it: only documentation changed (README.md)." in sealed(cli, desk, {"README.md": "Says hi.\n"})["say"]


def test_a_pull_request_opens_with_the_same_and_ends_with_the_trailers(cli, desk: Path, tmp_path: Path):
    git(tmp_path, "init", "-q", "--bare", str(tmp_path / "origin.git"))
    git(desk, "remote", "add", "origin", str(tmp_path / "origin.git"))
    body = sealed(cli, desk, BYE, "ask @someone about #12")["body"].split("\n")
    assert body[:3] == ["Assumed, instead of asking:", "", "1. ask @&#8203;someone about #&#8203;12"]
    assert CHECKED in body and body[-2].startswith("Factory-Verify: pass ") and body[-1] == "Factory-Feature: none"


def test_the_run_keeps_the_report_without_the_texts_made_from_it(cli, desk: Path):
    sealed(cli, desk, BYE)
    history = json.loads((desk / ".factory/runs/t1.json").read_text(encoding="utf-8"))["history"]
    kept = next(entry["detail"] for entry in history if entry["event"] == "report")
    assert "summary" in kept and not {"say", "body"} & set(kept)


def test_a_lane_that_landed_says_where(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    assert cli(lane, "seal", "t1", "--session", "t1")[1]["report"]["say"].split("\n")[-1] == "Merged into dev."
