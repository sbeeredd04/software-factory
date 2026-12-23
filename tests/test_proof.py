"""A change with no test that fails without it (proof.py): documentation and a kept behaviour pass, and the report says so."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import run_cli
from factory_cli import verify_shell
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
