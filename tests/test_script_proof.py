"""A green project script is no evidence that the same assertion fails without the change."""

from pathlib import Path

import pytest
from conftest import run_cli
from factory_cli import proof
from test_change_runner import begun
from test_overturned import write


@pytest.mark.parametrize("assertion", ["assert price == 9", "assert True"])
def test_the_brief_distinguishes_a_passing_script_from_change_proof(project: Path, assertion: str):
    command = "python3 -B check_price.py"
    begun(project, {"price.py": "price = 10\n"}, command)
    write(project, {"price.py": "price = 9\n", "check_price.py": f"from price import price\n{assertion}\n"})
    code, data, _ = run_cli(project, "verify", "t1", "--session", "s")
    assert (code, data["verdict"], data["phase"]) == (0, "fail", "build")
    assert [(e["command"], e["result"]) for e in data["evidence"] if e["check"] == "test"] == [(command, "pass")]
    assert not any(e["check"] == "change-test" for e in data["evidence"])
    detail = next(e["detail"] for e in data["evidence"] if e["check"] == "discriminate")
    assert "check_price.py" in detail and "test files among them: none" in detail
    for text in (detail, data["brief"]):
        assert "Project check passed" in text and "base failure" in text
        assert "fresh intake" in text and "freeze the assertion" in text
        assert "--same-behaviour" not in text


@pytest.mark.parametrize("command", [
    "python3 -c 'print(1)' check.py", "python3 main.py check.py", "python3 -B check.py && true",
    "python3 -B $CHECK.py", "python3 -B check.py # ignored", "python3 check.py extra.py",
    "python3 -B ../check.py", "python3 -B -x.py", "python3 'check.py", "python3 -B unrelated.py",
])
def test_no_guess_about_shell_text_or_unrelated_paths(command: str):
    assert not proof.direct_script(command, ["check.py", "extra.py", "-x.py"])


def test_one_script_path_even_when_quoted():
    assert proof.direct_script("python3 -B './a b/new check.py'", ["a b/new check.py"]) == "a b/new check.py"


def test_a_red_script_does_not_get_the_green_script_advice(project: Path):
    begun(project, {"price.py": "price = 10\n"}, "python3 -B check_price.py")
    write(project, {"price.py": "price = 8\n", "check_price.py": "from price import price\nassert price == 9\n"})
    code, data, _ = run_cli(project, "verify", "t1", "--session", "s")
    assert code == 0 and data["verdict"] != "pass"
    assert "Project check passed" not in data["brief"]


@pytest.mark.parametrize("script,lay", [("test_price.py", frozenset()), ("check.py", frozenset({"check.py"}))])
def test_it_does_not_relabel_recognized_or_preexisting_tests(tmp_path: Path, script: str, lay: frozenset[str]):
    item = {"detail": "original"}
    check = {"command": f"python3 {script}", "result": "pass", "check": "test"}
    proof.explain_script(tmp_path, item, [script], lay, [check])
    assert item == {"detail": "original"}
