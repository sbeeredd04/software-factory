"""The text a sealed run gives the director (say.py): what was checked, what was not, one numbered list, where the work is."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import PLUGIN, git, run_cli
from factory_cli import say
from factory_cli.common import Context
from test_first_run import APP, TEST, begin, repository, set_up
from test_land import finish, integration, start
from test_overturned import write
from test_quick_suite import seconds

CHECKED = "Checked: a test fails without the change and passes with it; the whole test suite passes."
EDIT = ". To change an item, give its number and the replacement."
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
        CHECKED, "Assumptions (1–2)" + EDIT, "1. the greeting has no comma, because the old one had none", "2. guests are greeted too",
        "The work is on branch factory/t1, not merged into main."]


def test_a_run_that_decided_nothing_alone_has_no_list(cli, desk: Path):
    assert sealed(cli, desk, BYE)["say"].split("\n") == [CHECKED, "The work is on branch factory/t1, not merged into main."]


def test_an_earlier_test_that_no_longer_holds_is_called_one(cli, desk: Path):
    assert sealed(cli, desk, HELLO)["say"].split("\n")[1:3] == [
        "Earlier tests overturned (1)" + EDIT, "1. the earlier test test_greet no longer holds (test_app.py)"]


def test_an_earlier_test_of_a_runner_that_names_none_reads_as_one_sentence(cli, tmp_path: Path):
    """The line said 'the earlier test an earlier test no longer holds': each line is a whole sentence where it is made."""
    project = repository(tmp_path / "p", "main")
    write(project, {"app.txt": "old\n", "web/a.test.js": "grep -qx old app.txt\n"})
    for command in (["setup"], ["config", "set-checks", "--test", "sh web/a.test.js"], ["setup", "--commit"]):
        assert cli(project, *command)[0] == 0
    assert begin(cli, project)[0] == 0
    said = sealed(cli, project, {"app.txt": "new\n", "web/a.test.js": "grep -qx new app.txt\n"})["say"]
    assert said.split("\n")[1:3] == ["Earlier tests overturned (1)" + EDIT, "1. an earlier test no longer holds (web/a.test.js)"]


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


def test_a_struck_line_keeps_its_number_in_the_pull_request_and_says_what_holds_instead(cli, desk: Path, tmp_path: Path):
    git(tmp_path, "init", "-q", "--bare", str(tmp_path / "origin.git"))
    git(desk, "remote", "add", "origin", str(tmp_path / "origin.git"))
    sealed(cli, desk, BYE, "guests are greeted too", "the greeting has no comma")
    assert run_cli(desk, "strike", "t1", "1", "--session", "s", stdin="Guests get no greeting\n")[0] == 0
    assert cli(desk, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    body = cli(desk, "seal", "t1", "--session", "s")[1]["report"]["body"].split("\n")
    assert body[2:4] == ["1. guests are greeted too (struck; what holds instead: Guests get no greeting)", "2. the greeting has no comma"]


def passed(desk: Path, *items: dict) -> dict:
    """A run whose last verdict saw these items."""
    return {"ticket": "t1", "history": [{"event": "verdict", "detail": {"verdict": "pass", "evidence": list(items)}}]}


def test_the_whole_suite_passes_only_when_every_test_command_ran_whole_and_passed(cli, desk: Path):
    """One green command of two is named; the other, which did not end, is named as not checked."""
    quick, slow = "python3 -m pytest -q unit", "python3 -m pytest -q e2e"
    assert cli(desk, "config", "set-checks", "--test", quick, "--test", slow)[0] == 0
    ctx = Context(project=desk, plugin_root=PLUGIN)
    late = {"check": "suite", "command": slow, "result": "skipped", "detail": "does not end within 3 s, so only the tests related to the change ran"}
    green = {"check": "suite", "command": quick, "result": "pass", "detail": ""}
    assert say.checked(ctx, passed(desk, green, late)) == ([f"{quick} passes"], [f"{slow}, which does not end within 3 s"])
    assert say.checked(ctx, passed(desk, green, {**green, "check": "test", "command": slow}))[0] == ["the whole test suite passes"]


def test_a_verdict_recorded_by_hand_without_results_still_seals(cli, desk: Path, tmp_path: Path):
    """factory run verdict takes items that lack a key. They say nothing, and seal must not end in a KeyError over them."""
    write(desk, BYE)
    assert cli(desk, "run", "advance", "t1", "verify", "--session", "s")[0] == 0
    evidence = tmp_path / "evidence.json"
    evidence.write_text('["a note"]', encoding="utf-8")
    verdict = ("run", "verdict", "t1", "--verdict", "pass", "--session", "s", "--evidence-file", str(evidence))
    assert cli(desk, *verdict)[1]["error"]["code"] == "invalid_evidence"
    evidence.write_text('[{"check": "test"}, {"detail": "looked at it"}]', encoding="utf-8")
    assert cli(desk, *verdict)[1]["phase"] == "integrate"
    code, data, _ = cli(desk, "seal", "t1", "--session", "s")
    assert code == 0 and data["report"]["say"] == "The work is on branch factory/t1, not merged into main.", data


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


@pytest.mark.parametrize("choice", [False, True])
def test_recorded_limits_do_not_imply_the_worker_decided_them(cli, desk: Path, choice):
    write(desk, BYE)
    assert cli(desk, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    args = ("assume", "t1", "--session", "s")
    if choice:
        assert cli(desk, *args, stdin="use an informal tone")[0] == 0
    limits = ["The owner requires a short greeting", "Only returning guests get a farewell"]
    assert cli(desk, *args, "--limits", stdin="\n".join(limits))[0] == 0
    report = cli(desk, "seal", "t1", "--session", "s")[1]["report"]["say"].splitlines()
    heading = "Assumptions (1) · Limits (2–3)" if choice else "Limits (1–2)"
    assert report[1] == heading + ". To change an item, give its number and the replacement."
    start = 2 + int(choice)
    assert report[start:start+2] == [f"{n}. {line}" for n, line in enumerate(limits, 1+int(choice))]
