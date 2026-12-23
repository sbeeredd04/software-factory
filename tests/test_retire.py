"""`factory retire`: a frozen example gives way to what the director ruled since, and to nothing else (AD-7)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import PLUGIN, run_cli
from factory_cli import retire as retirement
from factory_cli.common import Context
from test_assumed import UNATTENDED
from test_first_run import begin, repository, set_up
from test_overturned import HEAD, ONE, write

PICK = "A dozen costs ten percent less"
RULE = "A dozen costs twenty percent less"
NAME = "accept-dozen.sh"
CHECK = "test \"$(python3 -c 'from price import price; print(price(12))')\" = 1080\n"


def dozen(project: Path, unit: int) -> None:
    write(project, {"price.py": f"def price(n):\n    return n * {unit} if n == 12 else n * 100\n",
                    "tests/test_price.py": f"{HEAD}{ONE}\n\ndef test_dozen():\n    assert price(12) == {12 * unit}\n"})


def picked(cli, tmp_path: Path) -> Path:
    """A verified run whose frozen example holds the agent's own pick."""
    project = repository(tmp_path / "p", "main")
    write(project, {"price.py": "def price(n):\n    return n * 100\n", "tests/test_price.py": HEAD + ONE})
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    examples = project / ".factory/tickets/t1/examples"
    examples.mkdir(parents=True)
    (examples / NAME).write_text(CHECK, encoding="utf-8")
    (examples / "NO_REJECT.md").write_text("Nothing is refused.\n", encoding="utf-8")
    assert cli(project, "freeze", "t1")[0] == 0
    assert cli(project, "assume", "t1", "--session", "s", "--text", PICK)[0] == 0
    dozen(project, 90)
    assert verify(cli, project, "t1")["verdict"] == "pass"
    return project


@pytest.fixture
def shop(cli, tmp_path: Path) -> Path:
    """That run, finished."""
    project = picked(cli, tmp_path)
    assert cli(project, "seal", "t1", "--session", "s")[1]["phase"] == "done"
    return project


def verify(cli, project: Path, ticket: str) -> dict:
    return cli(project, "verify", ticket, "--session", "s")[1]


def retire(project: Path, entry: str = "I1", example: str = f"t1/{NAME}", ticket: str = "t1-fix-1", env: dict | None = None) -> tuple[int, dict]:
    return run_cli(project, "retire", ticket, example, "--entry", entry, "--session", "s", env=env)[:2]


def rework(cli, project: Path) -> dict:
    """The director strikes the pick; the follow-up builds the rule that holds instead."""
    data = run_cli(project, "strike", "t1", "1", "--session", "s", stdin=f"{RULE}\n")[1]
    code, begun, _ = cli(project, *data["next_step"].split()[1:])
    assert code == 0, begun
    dozen(project, 80)
    return verify(cli, project, "t1-fix-1")


def test_a_struck_pick_can_be_taken_out_of_the_checks_and_is_listed(cli, shop: Path):
    data = rework(cli, shop)
    assert data["verdict"] == "fail" and f"factory retire t1-fix-1 t1/{NAME} --entry I1 --session s" in data["brief"]
    code, said = retire(shop)
    assert (code, said["holds_instead"], said["next_step"]) == (0, RULE, "factory verify t1-fix-1 --session s")
    data = verify(cli, shop, "t1-fix-1")
    assert data["verdict"] == "pass"
    assert data["overturned"][0] == f"{NAME}, a frozen example of t1, no longer holds: {RULE} (I1)"
    assert [item["detail"] for item in data["evidence"] if item["check"].endswith(NAME)] == ["retired: I1 holds instead"]
    assert cli(shop, "verify-lock", "t1")[1]["ok"] is True


def test_the_later_checks_leave_it_out_too(cli, shop: Path):
    rework(cli, shop)
    assert cli(shop, "regress")[1]["error"]["code"] == "regression"
    retire(shop)
    code, data = cli(shop, "regress")[:2]
    assert (code, data["cases"]) == (0, 0)


@pytest.mark.parametrize("entry, example, code", [("I9", f"t1/{NAME}", "no_ruling"), ("I1", "t1/accept-none.sh", "not_found"),
                                                  ("I1", NAME, "not_found")])
def test_it_takes_a_ruling_and_an_example_that_exist(cli, shop: Path, entry: str, example: str, code: str):
    rework(cli, shop)
    assert retire(shop, entry, example)[1]["error"]["code"] == code


def before_the_run(shop: Path) -> None:
    """Every entry of the intent record is older than the run now."""
    log = shop / ".factory/intent/log.jsonl"
    log.write_text(log.read_text(encoding="utf-8").replace('"at": "2', '"at": "1'), encoding="utf-8")
    assert run_cli(shop, "intent", "render")[0] == 0


def test_the_command_in_the_brief_holds_a_name_with_a_space(cli, shop: Path):
    rework(cli, shop)
    failing = [{"check": "regress t1/examples/accept-a dozen.sh", "result": "fail"}]
    said = retirement.hint(Context(project=shop, plugin_root=PLUGIN), "t1-fix-1", "s", failing)
    assert "factory retire t1-fix-1 't1/accept-a dozen.sh' --entry I1 --session s" in said


def test_a_ruling_from_before_the_run_or_a_note_does_not_count(cli, shop: Path):
    assert cli(shop, "intent", "append", "--type", "decision", "--text", "Prices are whole numbers")[1]["id"] == "I1"
    rework(cli, shop)
    assert cli(shop, "intent", "append", "--type", "note", "--text", "Dozens sell well")[1]["id"] == "I3"
    assert retire(shop, "I3")[1]["error"]["code"] == "no_ruling"
    before_the_run(shop)
    assert retire(shop, "I1")[1]["error"]["code"] == "no_ruling"


def test_the_rule_of_a_struck_line_counts_however_long_it_has_been_on_record(cli, shop: Path):
    """strike reuses a rule that is in force already, such as one the agent overlooked; the rework must still get past the example."""
    assert cli(shop, "intent", "append", "--type", "decision", "--text", RULE)[1]["id"] == "I1"
    before_the_run(shop)
    rework(cli, shop)
    assert retire(shop)[0] == 0
    assert verify(cli, shop, "t1-fix-1")["verdict"] == "pass"


def struck_on_a_later_run(cli, shop: Path) -> dict:
    """A second run on the same branch keeps the pick of the first, and the director strikes it there with a rule that is older
    than both; the verify of its follow-up."""
    assert cli(shop, "intent", "append", "--type", "decision", "--text", RULE)[1]["id"] == "I1"
    before_the_run(shop)
    assert cli(shop, "begin", "t2", "--session", "s", "--lane", "fast", "--ask", "price of six", "--branch", "factory/t1")[0] == 0
    assert cli(shop, "assume", "t2", "--session", "s", "--text", f"{PICK}, as t1 has it")[0] == 0
    write(shop, {"price.py": "def price(n):\n    return n * {12: 90, 6: 95}.get(n, 100)\n",
                 "tests/test_six.py": f"{HEAD}def test_six():\n    assert price(6) == 570\n"})
    assert verify(cli, shop, "t2")["verdict"] == "pass"
    assert cli(shop, "seal", "t2", "--session", "s")[1]["phase"] == "done"
    data = run_cli(shop, "strike", "t2", "1", "--session", "s", stdin=f"{RULE}\n")[1]
    assert data["entry"] == "I1"
    assert cli(shop, *data["next_step"].split()[1:])[0] == 0
    write(shop, {"price.py": "def price(n):\n    return n * {12: 80, 6: 95}.get(n, 100)\n",
                 "tests/test_price.py": f"{HEAD}{ONE}\n\ndef test_dozen():\n    assert price(12) == 960\n"})
    return verify(cli, shop, "t2-fix-1")


def test_the_example_of_an_earlier_run_gives_way_to_a_line_struck_on_a_later_one(cli, shop: Path):
    """The director ruled when they struck the line, whichever run it stands on and however old the entry with the rule is."""
    assert f"factory retire t2-fix-1 t1/{NAME} --entry I1 --session s" in struck_on_a_later_run(cli, shop)["brief"]
    assert retire(shop, ticket="t2-fix-1")[0] == 0
    assert verify(cli, shop, "t2-fix-1")["verdict"] == "pass"


def test_a_line_struck_before_the_run_began_retires_none_of_its_examples(cli, shop: Path):
    struck_on_a_later_run(cli, shop)
    path = shop / ".factory/runs/t2.json"
    kept = json.loads(path.read_text(encoding="utf-8"))
    next(entry for entry in kept["history"] if entry["event"] == "struck")["at"] = "1026-01-01T00:00:00Z"
    path.write_text(json.dumps(kept), encoding="utf-8")
    assert retire(shop, ticket="t2-fix-1")[1]["error"]["code"] == "no_ruling"


def test_the_brief_names_every_ruling_since_and_the_struck_lines_first(cli, shop: Path):
    assert cli(shop, "intent", "append", "--type", "decision", "--text", "Half a dozen costs the full price")[1]["id"] == "I1"
    brief = rework(cli, shop)["brief"]
    assert f"(the rulings since are I2: {RULE}; I1: Half a dozen costs the full price)" in brief
    assert f"factory retire t1-fix-1 t1/{NAME} --entry ID --session s, with the id of that ruling" in brief


def test_a_struck_retirement_counts_again_and_keeps_its_number(cli, tmp_path: Path):
    """The report lists a retired example by number so that strike takes it back: the example is checked again, the line stays."""
    project = picked(cli, tmp_path)
    assert run_cli(project, "strike", "t1", "1", "--session", "s", stdin=f"{RULE}\n")[0] == 0
    dozen(project, 80)
    assert verify(cli, project, "t1")["verdict"] == "fail"
    assert retire(project, ticket="t1")[0] == 0
    line = verify(cli, project, "t1")["overturned"][0]
    assert run_cli(project, "strike", "t1", "2", "--session", "s", stdin=f"{PICK} after all\n")[1]["struck"] == line
    dozen(project, 85)
    data = verify(cli, project, "t1")
    assert [item["result"] for item in data["evidence"] if item["check"].endswith(NAME)] == ["fail"]
    assert retire(project, ticket="t1")[1]["error"]["code"] == "no_ruling"
    dozen(project, 90)
    data = verify(cli, project, "t1")
    assert data["verdict"] == "pass", data["evidence"]
    listed = cli(project, "assumed")[1]["runs"][0]["overturned"]
    assert [(entry["n"], entry["text"], entry["struck"]) for entry in listed] == [(2, line, f"{PICK} after all")]


def test_an_unattended_session_parks_instead(cli, shop: Path):
    rework(cli, shop)
    assert retire(shop, env=UNATTENDED)[1]["error"]["code"] == "attended_only"


def test_a_broken_example_of_an_earlier_ticket_names_how_a_ruling_is_recorded_and_used(cli, shop: Path):
    """The new ask may say the opposite of what the earlier ticket froze. No ruling is on record yet, so the brief says how the
    director's words get there, and that it is for their words only; the commands work as they are written."""
    assert cli(shop, "begin", "t2", "--session", "s", "--ask", "a dozen costs 960 from now on", "--branch", "factory/t1")[0] == 0
    dozen(shop, 80)
    brief = verify(cli, shop, "t2")["brief"]
    assert "factory intent append --type decision <<'TEXT'" in brief and "Only for words the director gave" in brief
    assert f"factory retire t2 t1/{NAME} --entry <the id it prints> --session s" in brief
    said = run_cli(shop, "intent", "append", "--type", "decision", stdin="- A dozen costs 960 from now on\n")[1]
    assert f"factory retire t2 t1/{NAME} --entry {said['id']} --session s" in verify(cli, shop, "t2")["brief"]
    assert retire(shop, said["id"], ticket="t2")[0] == 0
    data = verify(cli, shop, "t2")
    assert data["verdict"] == "pass" and data["overturned"][0].startswith(f"{NAME}, a frozen example of t1, no longer holds")


def test_a_runs_own_broken_example_without_a_ruling_is_a_plain_fail(cli, tmp_path: Path):
    """The examples of the ticket at work say what it asks for. Nothing invites the run to take them out."""
    project = picked(cli, tmp_path)
    dozen(project, 80)
    data = verify(cli, project, "t1")
    assert data["verdict"] == "fail" and "retire" not in data["brief"] and "intent append" not in data["brief"]


def test_an_unattended_run_is_told_of_no_way_around_an_earlier_example(cli, shop: Path):
    assert cli(shop, "begin", "t2", "--session", "s", "--ask", "a dozen costs 960 from now on", "--branch", "factory/t1")[0] == 0
    dozen(shop, 80)
    code, data, _ = cli(shop, "verify", "t2", "--session", "s", env=UNATTENDED)
    assert code == 0 and data["verdict"] == "fail", data
    assert "retire" not in data["brief"] and "intent append" not in data["brief"]


def test_an_open_run_takes_back_its_own_example(cli, shop: Path):
    assert cli(shop, "begin", "t2", "--session", "s", "--lane", "fast", "--ask", "price of twenty", "--branch", "factory/t1")[0] == 0
    examples = shop / ".factory/tickets/t2/examples"
    examples.mkdir(parents=True)
    (examples / "accept-one.sh").write_text(CHECK.replace("price(12)", "price(20)").replace("1080", "1500"), encoding="utf-8")
    (examples / "NO_REJECT.md").write_text("Nothing is refused.\n", encoding="utf-8")
    assert cli(shop, "freeze", "t2")[0] == 0
    assert cli(shop, "assume", "t2", "--session", "s", "--text", "Twenty cost 1500")[0] == 0
    run_cli(shop, "strike", "t2", "1", "--session", "s", stdin="Twenty cost 1600\n")
    write(shop, {"price.py": "def price(n):\n    return {12: 1080, 20: 1600}.get(n, n * 100)\n",
                 "tests/test_twenty.py": f"{HEAD}def test_twenty():\n    assert price(20) == 1600\n"})
    assert "factory retire t2 t2/accept-one.sh --entry I1" in verify(cli, shop, "t2")["brief"]
    assert retire(shop, example="t2/accept-one.sh", ticket="t2")[0] == 0
    assert verify(cli, shop, "t2")["verdict"] == "pass"
