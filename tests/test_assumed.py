"""What the agent assumed reaches the director. `factory assume` stands in for a question, so its text must be
in what the director reads: the report seal tells the agent to repeat, and the pull request an unattended run opens."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from conftest import REPO
from factory_cli import assume as assume_module
from test_authority import UNATTENDED
from test_land import finish, integration, start
from test_land_remote import GREEN, calls, remote_land, remote_lane
from test_lean import SESSION, TICKET
from test_seal_completes import built, seal, verify

ONE = "names are matched without case, because the import file mixes both"
TWO = "an empty file is an error, because the old importer raised"


def assume(cli, project: Path, text: str, ticket: str = TICKET, session: str = SESSION, at: str = "2026-01-01T00:00:00Z"):
    code, data, _ = cli(project, "assume", ticket, "--session", session, "--text", text, env={"FACTORY_NOW": at})
    assert code == 0, data
    return data


def body(tmp_path: Path) -> str:
    create = next(args for args in calls(tmp_path) if args[:2] == ["pr", "create"])
    return create[create.index("--body") + 1]


def test_the_summary_says_what_was_assumed(cli, project: Path):
    built(cli, project)
    assume(cli, project, ONE)
    assume(cli, project, TWO)
    assert verify(cli, project)[0] == 0
    code, data = seal(cli, project)
    assert code == 0 and data["phase"] == "done", data
    assert f"Assumed: 1. {ONE}; 2. {TWO}. The director changes one by striking its number." in data["report"]["summary"]
    assert data["report"]["assumptions"] == [ONE, TWO]


def test_an_assumption_recorded_twice_is_said_once(cli, project: Path):
    built(cli, project)
    assume(cli, project, ONE)
    assume(cli, project, ONE)
    assert verify(cli, project)[0] == 0
    assert seal(cli, project)[1]["report"]["summary"].count(ONE) == 1


def test_a_run_that_assumed_nothing_says_nothing(cli, project: Path):
    built(cli, project)
    assert verify(cli, project)[0] == 0
    report = seal(cli, project)[1]["report"]
    assert "Assumed" not in report["summary"] and report["assumptions"] == []


def test_a_landed_lane_says_what_was_assumed(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    assume(cli, lane, ONE, "t1", "t1")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    code, data, _ = cli(lane, "seal", "t1", "--session", "t1")
    assert code == 0 and data["phase"] == "done", data
    assert f"Assumed: 1. {ONE}." in data["report"]["summary"]


def test_an_unattended_pull_request_says_what_was_assumed(cli, project: Path, tmp_path: Path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=UNATTENDED)[0] == 0
    assume(cli, lane, ONE, "t1", "t1")
    code, data = remote_land(cli, lane, env, UNATTENDED)
    assert code == 0 and data["pr"] == 7, data
    assert f"1. {ONE}" in body(tmp_path).splitlines()


def test_the_trailers_stay_the_last_lines_of_the_pull_request(cli, project: Path, tmp_path: Path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    assume(cli, lane, ONE, "t1", "t1")
    data = remote_land(cli, lane, env)[1]
    assert body(tmp_path).splitlines()[-2:] == data["trailers"]


def test_a_pull_request_with_nothing_assumed_says_what_was_checked(cli, project: Path, tmp_path: Path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    data = remote_land(cli, lane, env)[1]
    assert body(tmp_path).splitlines() == ["Checked: a test fails without the change and passes with it.", "", *data["trailers"]]


def assumed(cli, project: Path, *args: str):
    return cli(project, "assumed", *args)[:2]


def test_assumed_lists_every_run_the_latest_first(cli, project: Path):
    integration(cli, project)
    for ticket, at in (("t1", "2026-01-01T00:05:00Z"), ("t2", "2026-01-01T00:10:00Z")):
        assume(cli, start(cli, project, ticket, "test -f built.txt"), f"{ticket} choice", ticket, ticket, at)
    code, data = assumed(cli, project)
    assert code == 0 and [run["ticket"] for run in data["runs"]] == ["t2", "t1"], data
    assert data["runs"][0]["assumptions"] == [{"n": 1, "at": "2026-01-01T00:10:00Z", "text": "t2 choice"}]


def test_assumed_since_a_time_leaves_out_what_came_before(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "test -f built.txt")
    assume(cli, lane, ONE, "t1", "t1", "2026-01-01T00:05:00Z")
    assume(cli, lane, TWO, "t1", "t1", "2026-01-01T00:10:00Z")
    data = assumed(cli, project, "--since", "2026-01-01T00:07:00Z")[1]
    assert [entry["text"] for run in data["runs"] for entry in run["assumptions"]] == [TWO]


def test_assumed_since_a_day_starts_at_midnight(cli, project: Path):
    integration(cli, project)
    assume(cli, start(cli, project, "t1", "test -f built.txt"), ONE, "t1", "t1")
    found = [len(assumed(cli, project, "--since", day)[1]["runs"]) for day in ("2026-01-01", "2026-01-02")]
    assert found == [1, 0]


def test_assumed_since_a_time_with_an_offset_means_that_moment(cli, project: Path):
    integration(cli, project)
    assume(cli, start(cli, project, "t1", "test -f built.txt"), ONE, "t1", "t1", "2026-01-01T00:10:00Z")
    found = [len(assumed(cli, project, "--since", since)[1]["runs"])
             for since in ("2026-01-01T02:05:00+02:00", "2025-12-31T22:15:00-02:00", "2026-01-01T00:05:00")]
    assert found == [1, 0, 1]


def test_what_a_pull_request_says_is_plain_text(cli, project: Path, tmp_path: Path):
    """GitHub reads names, issue numbers and markup in a body; an assumption is only words, for the director."""
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    assume(cli, lane, f"fixes #45 as @octocat asked <!-- hidden --> in `a_b` of {Path.home()}/app, see https://github.com/o/r/issues/9",
           "t1", "t1")
    remote_land(cli, lane, env)
    line = next(line for line in body(tmp_path).splitlines() if line.startswith("1. "))
    for live in ("#45", "@octocat", "https://github.com", str(Path.home())):
        assert live not in line
    assert line == ("1. fixes #&#8203;45 as @&#8203;octocat asked \\<!-- hidden --\\> in \\`a\\_b\\` of \\~/app, "
                    "see https:&#8203;//github.com/o/r/issues/9")


@pytest.mark.parametrize("before", ["", "/mnt/c", "vscode://file", "file://", "("])
def test_a_home_folder_is_shortened_wherever_it_is_mounted(before: str):
    folder = "/".join(("", "Users", "ana"))
    said = assume_module.plain(f"runs in {before}{folder}/shop")
    assert "ana" not in said and said.endswith("\\~/shop")


def test_a_file_name_is_not_a_home_folder(cli, project: Path, tmp_path: Path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    page, other, folder = ("/".join(parts) for parts in (("src", "home", "feed.tsx"), ("..", "Users", "list.py"), ("", "home", "ada")))
    assume(cli, lane, f"at most 20 cards ({page}, {other}), as in {folder}/notes, file://{folder}/a", "t1", "t1")
    remote_land(cli, lane, env)
    line = next(line for line in body(tmp_path).splitlines() if line.startswith("1. "))
    assert line == f"1. at most 20 cards ({page}, {other}), as in \\~/notes, file:&#8203;//\\~/a"


def test_an_assumption_comes_on_standard_input_as_it_is_written(cli, project: Path):
    """In double quotes the shell runs what stands between backticks, and its output would be published."""
    built(cli, project)
    code, data, _ = cli(project, "assume", TICKET, "--session", SESSION, stdin="the settings come from `env`,\nnot \"$HOME\"\n")
    assert (code, data["assumptions"]) == (0, ['the settings come from `env`, not "$HOME"'])
    code, data, _ = cli(project, "assume", TICKET, "--session", SESSION, stdin=" \n")
    assert (code, data["error"]["code"]) == (1, "invalid_assumption")


def test_several_choices_go_in_one_call_a_dash_in_front_of_each(cli, project: Path):
    built(cli, project)
    code, data, _ = cli(project, "assume", TICKET, "--session", SESSION, stdin="- the fee is 5 euros,\n  as in the README\n- no refund\n")
    assert (code, data["assumptions"]) == (0, ["the fee is 5 euros, as in the README", "no refund"])


THREE = "names are matched as they are written, because the lookup by surname needs the case"


def instead(cli, project: Path, number: int, text: str):
    return cli(project, "assume", TICKET, "--session", SESSION, "--instead", str(number), "--text", text)[:2]


def test_a_choice_that_a_later_one_overturns_is_said_again_at_its_place(cli, project: Path):
    built(cli, project)
    assume(cli, project, ONE)
    assume(cli, project, TWO)
    code, data = instead(cli, project, 1, THREE)
    assert code == 0 and data["assumptions"] == [THREE, TWO], data
    assert verify(cli, project)[0] == 0
    assert f"Assumed: 1. {THREE}; 2. {TWO}." in seal(cli, project)[1]["report"]["summary"]


def test_a_choice_said_again_after_a_report_shows_what_the_report_said():
    said = [{"event": "assumption", "at": "1", "detail": {"text": ONE}}, {"event": "assumption", "at": "2", "detail": {"text": TWO}}]
    again = {"event": "assumption", "at": "4", "detail": {"text": THREE, "instead": ONE}}
    shown = [assume_module.shown(line) for line in assume_module.lines({"history": [*said, {"event": "report", "at": "3", "detail": {}}, again]})]
    assert shown == [f"{THREE} (before: {ONE})", TWO]
    assert [line["text"] for line in assume_module.lines({"history": [*said, again]})] == [THREE, TWO]
    assert "was" not in assume_module.lines({"history": [*said, again]})[0]


def test_a_choice_said_again_needs_its_number_one_choice_and_new_words(cli, project: Path):
    built(cli, project)
    assume(cli, project, ONE)
    assume(cli, project, TWO)
    assert "it assumes: 1. " in instead(cli, project, 3, THREE)[1]["error"]["message"]
    assert instead(cli, project, 1, TWO)[1]["error"]["code"] == "invalid_assumption"
    assert instead(cli, project, 1, f"- {THREE}\n- another")[1]["error"]["code"] == "invalid_assumption"
    assert cli(project, "assume", TICKET, "--session", SESSION, "--limits", "--instead", "1", stdin="none\n")[1]["error"]["code"] == "invalid_assumption"


def test_a_struck_line_is_not_said_again(cli, project: Path):
    built(cli, project)
    assume(cli, project, ONE)
    code, data, _ = cli(project, "strike", TICKET, "1", "--session", SESSION, stdin="Names keep their case.\n")
    assert code == 0, data
    assert cli(project, "intent", "append", "--type", "decision", "--text", "Use lower case", "--supersedes", data["entry"])[0] == 0
    error = instead(cli, project, 1, THREE)[1]["error"]
    assert error["code"] == "already_struck"
    assert "intent show" in error["message"] and "Names keep their case" not in error["message"]


@pytest.mark.parametrize("folder", ["plugins/factory/skills", "plugins/factory/factory_cli", "plugins/factory/agents"])
def test_nothing_tells_the_agent_to_put_an_assumption_in_double_quotes(folder: str):
    for path in sorted((REPO / folder).rglob("*")):
        if path.suffix in (".md", ".py"):
            told = " ".join(path.read_text(encoding="utf-8").replace('\\"', '"').split())
            assert not re.search(r'factory assume [^`]*--text "', told), path


def test_assumed_refuses_a_date_it_cannot_read(cli, project: Path):
    integration(cli, project)
    code, data = assumed(cli, project, "--since", "yesterday")
    assert (code, data["error"]["code"]) == (1, "invalid_since")
