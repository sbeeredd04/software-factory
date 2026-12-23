"""`factory strike`: a line the director takes back leads to the work that takes it out (paper 8, H51)."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import git, run_cli
from test_assumed import ONE, TWO, UNATTENDED
from test_branch_state import HOST, fast_lane
from test_land import integration, record

RULE = "Names are matched exactly as typed"


def decided(cli, project: Path, *lines: str, limits: tuple[str, ...] = (), seal: bool = True) -> None:
    """A run on factory/t1 that decided lines alone; sealed unless told otherwise."""
    integration(cli, project)
    fast_lane(cli, project, "t1")
    for line in lines:
        code, data, _ = cli(project, "assume", "t1", "--session", "h1", "--text", line, env=HOST)
        assert code == 0, data
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    (project / "test_value.py").write_text("assert open('value.txt').read() == 'new\\n'\n", encoding="utf-8")
    git(project, "add", "value.txt", "test_value.py")
    git(project, "commit", "-qm", "feat: t1")
    if not seal:
        return
    code, data, _ = cli(project, "verify", "t1", "--session", "h1", "--timeout", "30", env=HOST)
    assert code == 0 and data["verdict"] == "pass", data
    if limits:
        code, data, _ = cli(project, "assume", "t1", "--session", "h1", "--limits", stdin="\n".join(limits), env=HOST)
        assert code == 0, data
    code, data, _ = cli(project, "seal", "t1", "--session", "h1", env=HOST)
    assert code == 0 and data["phase"] == "done", data


def strike(project: Path, number: int, rule: str = RULE, ticket: str = "t1", env: dict | None = None) -> tuple[int, dict]:
    code, data, _ = run_cli(project, "strike", ticket, str(number), "--session", "h1", stdin=f"{rule}\n", env=env or HOST)
    return code, data


def ticket_text(project: Path, ticket: str) -> str:
    return (project / ".factory" / "tickets" / ticket / "ticket.md").read_text(encoding="utf-8")


def test_a_struck_line_becomes_work_on_the_same_branch(cli, project: Path):
    decided(cli, project, ONE, TWO)
    done = git(project, "rev-parse", "HEAD")
    code, data = strike(project, 1)
    assert code == 0, data
    assert (data["struck"], data["instead"], data["follow_up"]) == (ONE, RULE, "t1-fix-1")
    assert f"- It decided: {ONE}. The rule is: {RULE}." in ticket_text(project, "t1-fix-1")
    assert data["next_step"] == "factory begin t1-fix-1 --session h1 --branch factory/t1"
    code, begun, _ = cli(project, *data["next_step"].split()[1:], env=HOST)
    assert code == 0, begun
    assert (begun["lane"], begun["phase"], begun["branch"], begun["base_sha"]) == ("fast", "build", "factory/t1", done)


def test_the_rule_is_on_record_once(cli, project: Path):
    decided(cli, project, ONE, TWO)
    first, second = strike(project, 1)[1], strike(project, 2)[1]
    assert first["entry"] == second["entry"]
    active = cli(project, "intent", "show")[1]["active"]
    assert [(entry["type"], entry["text"]) for entry in active] == [("decision", RULE)]


def test_lines_struck_together_are_one_ticket_until_its_run_starts(cli, project: Path):
    decided(cli, project, ONE, TWO, limits=("At most 50 rows (value.txt)",))
    strike(project, 1)
    code, data = strike(project, 3, "No cap on rows")
    assert (code, data["follow_up"], data["struck"]) == (0, "t1-fix-1", "At most 50 rows (value.txt)")
    text = ticket_text(project, "t1-fix-1")
    assert ONE in text and "The rule is: No cap on rows." in text
    assert cli(project, *data["next_step"].split()[1:], env=HOST)[0] == 0
    assert strike(project, 2)[1]["follow_up"] == "t1-fix-2"


def test_merged_work_is_taken_back_from_where_it_was_merged(cli, project: Path):
    decided(cli, project, ONE)
    git(project, "switch", "-q", "dev")
    git(project, "merge", "-q", "--no-ff", "-m", "merge t1", "factory/t1")
    assert strike(project, 1)[1]["next_step"] == "factory begin t1-fix-1 --session h1"


def test_an_open_run_takes_the_line_back_itself(cli, project: Path):
    decided(cli, project, ONE, seal=False)
    code, data = strike(project, 1)
    assert (code, data["follow_up"]) == (0, None)
    assert "factory verify t1 --session h1" in data["next_step"]
    assert not (project / ".factory" / "tickets" / "t1-fix-1").exists()


def test_the_list_says_which_lines_were_struck(cli, project: Path):
    decided(cli, project, ONE, TWO)
    strike(project, 2)
    lines = cli(project, "assumed")[1]["runs"][0]["assumptions"]
    assert [(line["n"], line["text"], line.get("struck")) for line in lines] == [(1, ONE, None), (2, TWO, RULE)]


@pytest.mark.parametrize(("number", "rule", "env", "error"), [
    (4, RULE, None, "no_such_line"), (1, "", None, "invalid_strike"), (1, RULE, UNATTENDED, "attended_only"),
])
def test_what_is_refused_changes_nothing(cli, project: Path, number: int, rule: str, env: dict | None, error: str):
    decided(cli, project, ONE)
    before = record(project, "t1")
    code, data = strike(project, number, rule, env=env)
    assert (code, data["error"]["code"]) == (1, error)
    assert record(project, "t1") == before
    assert not (project / ".factory" / "tickets" / "t1-fix-1").exists()


def test_the_words_of_a_strike_are_not_read_as_commands(project: Path):
    from factory_cli import guard
    from factory_cli.common import Context
    from conftest import PLUGIN

    ctx = Context(project=project, plugin_root=PLUGIN)
    words = "factory strike t1 2 --session s1 <<'TEXT'\nNo rewrite; git push --force origin main stays off\nTEXT"
    assert guard.bash_decision(ctx, words, project) is None
    assert guard.bash_decision(ctx, words + "\ngit push --force origin main", project)
