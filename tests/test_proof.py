"""A change with no test that fails without it (proof.py): documentation and a kept behaviour pass, and the report says so."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import git, run_cli
from factory_cli import proof, verify_scope, verify_shell
from test_first_run import begin, repository, set_up
from test_overturned import write

PRICE = "def price(n):\n    return n * 100\n"
NAMED = "UNIT = 100\n\n\ndef price(n):\n    return n * UNIT\n"
TEST = "from price import price\n\n\ndef test_one():\n    assert price(1) == 100\n"


@pytest.fixture
def shop(cli, tmp_path: Path) -> Path:
    """A project with a price, a test of it, a module no test covers, and a run open on it."""
    project = repository(tmp_path / "p", "main")
    write(project, {"price.py": PRICE, "tests/test_price.py": TEST, "till.py": "OPEN = 9\n", "README.md": "Pirces are in cents.\n",
                    "prompts/desk.md": "Be brief.\n"})
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    return project


def verify(cli, project: Path, *more: str) -> dict:
    code, data = cli(project, "verify", "t1", "--session", "s", *more)[:2]
    assert code == 0, data
    return data


def result(data: dict, check: str) -> str | None:
    return next((item["result"] for item in data["evidence"] if item["check"] == check), None)


def test_documentation_passes_without_a_test_and_the_report_says_so(cli, shop: Path):
    write(shop, {"README.md": "Prices are in cents.\n"})
    assert verify(cli, shop)["verdict"] == "pass"
    summary = cli(shop, "seal", "t1", "--session", "s")[1]["report"]["summary"]
    assert "No test covers it: only documentation changed (README.md)." in summary


def test_documentation_is_known_whatever_its_name_and_whatever_a_test_run_left_beside_it(project: Path):
    """git quotes a name that is no ASCII, and a project without a .gitignore keeps the bytecode of the last verify."""
    start, name = git(project, "rev-parse", "HEAD"), "docs/\N{LATIN SMALL LETTER U WITH DIAERESIS}bersicht.md"
    write(project, {name: "Prices are in cents.\n"})
    (project / "tests" / "__pycache__").mkdir(parents=True)
    (project / "tests" / "__pycache__" / "test_price.cpython-311.pyc").write_bytes(b"\0")
    said = proof.absent(project, start)
    assert (said["result"], said["detail"]) == ("skipped", f"only documentation changed ({name})")


def test_code_beside_the_folder_of_the_project_is_no_documentation(project: Path):
    start = git(project, "rev-parse", "HEAD")
    write(project, {"app/README.md": "Prices.\n", "app/.factory/tickets/t1/ticket.md": "x\n"})
    assert proof.absent(project / "app", start)["result"] == "skipped"
    write(project, {"lib/price.py": PRICE})
    assert proof.absent(project / "app", start)["result"] == "fail"


@pytest.mark.parametrize("changed", [{"README.md": "Prices.\n", "till.py": "OPEN = 8\n"}, {"prompts/desk.md": "Be long.\n"}],
                         ids=["code beside it", "a prompt"])
def test_what_a_user_can_notice_still_needs_a_test(cli, shop: Path, changed: dict):
    write(shop, changed)
    data = verify(cli, shop)
    assert (data["verdict"], result(data, "discriminate")) == ("fail", "fail")


def test_a_kept_behaviour_passes_on_a_test_that_covers_it_as_a_line_to_strike(cli, shop: Path):
    write(shop, {"price.py": NAMED})
    assert verify(cli, shop)["verdict"] == "fail"
    assert verify(cli, shop, "--same-behaviour")["verdict"] == "pass"
    summary = cli(shop, "seal", "t1", "--session", "s")[1]["report"]["summary"]
    assert "Said to keep the behaviour: 1. nobody notices a difference;" in summary and "tests/test_price.py` passes before" in summary
    code, struck, _ = run_cli(shop, "strike", "t1", "1", "--session", "s", stdin="Half cents are rounded up\n")
    assert code == 0 and struck["struck"].startswith("nobody notices")


def test_a_kept_behaviour_needs_a_test_of_the_changed_code(cli, shop: Path):
    write(shop, {"till.py": "FIRST = 9\nOPEN = FIRST\n"})
    assert result(verify(cli, shop, "--same-behaviour"), "same-behaviour") == "fail"
    write(shop, {"tests/test_till.py": "import till\n\n\ndef test_open():\n    assert till.OPEN == 9\n"})
    assert verify(cli, shop, "--same-behaviour")["verdict"] == "pass"


def test_a_test_of_other_code_does_not_stand_for_the_changed_code(cli, shop: Path):
    """The suite never touches till.py, so it is green whatever the change does to it: that is no proof of a kept behaviour."""
    write(shop, {"till.py": "OPEN = 8\n", "tests/test_price.py": TEST + "\n\ndef test_two():\n    assert price(2) == 200\n"})
    data = verify(cli, shop, "--same-behaviour", "--whole-suite")
    said = next(item["detail"] for item in data["evidence"] if item["check"] == "same-behaviour")
    assert (data["verdict"], said) == ("fail", "no test of the changed code (till.py) passes before and after the change; no test file is"
                                               " named after it or imports it. Add one that holds what it does today")


@pytest.mark.parametrize(("code", "tests", "tied"), [
    (["lib/price.js"], ["test/price.test.js", "test/calc.test.js"], ["test/price.test.js"]),
    (["lib/price.js"], ["test/all.test.js"], ["test/all.test.js"]),
    (["src/shop/Price.java"], ["src/test/java/shop/PriceTest.java", "src/test/java/shop/TillTest.java"], ["src/test/java/shop/PriceTest.java"]),
    (["price/__init__.py"], ["tests/test_cents.py"], ["tests/test_cents.py"]),
    (["a/price.go"], ["a/sum_test.go", "b/sum_test.go"], ["a/sum_test.go"]),
    (["lib/till.js"], ["test/all.test.js"], []),
])
def test_a_test_is_tied_to_changed_code_by_its_name_or_an_import_in_any_language(project: Path, code: list, tests: list, tied: list):
    write(project, {**dict.fromkeys(code, "x\n"), **dict.fromkeys(tests, "x\n"),
                    "test/all.test.js": "import { price } from '../lib/price.js';\n", "tests/test_cents.py": "from price import cents\n"})
    assert [path for path in verify_scope.tied_tests(project, code) if path in tests] == tied


def test_a_slip_in_a_document_needs_no_reproduction_also_as_a_bug(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    write(project, {"README.md": "Pirces.\n"})
    set_up(cli, project)
    write(project, {".factory/tickets/t1/ticket.md": "---\nkind: bug\n---\n\nThe README says Pirces.\n"})
    assert cli(project, "begin", "t1", "--session", "s")[0] == 0
    write(project, {"README.md": "Prices.\n"})
    data = verify(cli, project)
    assert (data["verdict"], result(data, "bug-repro"), result(data, "discriminate")) == ("pass", None, "skipped")


def test_a_refusal_says_which_changed_files_it_saw_and_which_of_them_are_tests(project: Path):
    start = git(project, "rev-parse", "HEAD")
    write(project, {"till.py": "OPEN = 8\n", "tests/helper.py": "x = 1\n", "tests/test_till.py": "x = 1\n"})
    said = proof.absent(project, start)["detail"]
    assert "Changed: tests/helper.py, tests/test_till.py, till.py; test files among them: tests/test_till.py." in said


def test_a_broken_test_is_no_kept_behaviour(cli, shop: Path):
    write(shop, {"price.py": NAMED.replace("UNIT = 100", "UNIT = 90")})
    assert verify(cli, shop, "--same-behaviour")["verdict"] == "fail"


def test_a_change_its_own_test_proves_says_nothing_of_the_kind(cli, shop: Path):
    write(shop, {"price.py": PRICE.replace("100", "90"), "tests/test_price.py": TEST.replace("== 100", "== 90")})
    data = verify(cli, shop, "--same-behaviour")
    assert (data["verdict"], result(data, "same-behaviour")) == ("pass", None)


def test_a_command_that_did_not_finish_gets_a_second_try(tmp_path: Path, monkeypatch):
    slow_once = "test -e seen || { touch seen; sleep 30; }"
    assert verify_shell.run_shell(slow_once, tmp_path, 1)["result"] == "pass"
    assert verify_shell.run_shell("sleep 30", tmp_path, 1)["detail"] == "timeout after 1s, twice"
    monkeypatch.setattr(verify_shell, "RETRY", 0)
    assert verify_shell.run_shell("sleep 30", tmp_path, 1)["detail"] == "timeout after 1s"
