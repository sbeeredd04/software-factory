"""`factory config set-checks`: rewrites only [checks] in .factory/overrides.toml (ARCHITECTURE.md AD-5)."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from factory_cli.setup import OVERRIDES_TEMPLATE

BEFORE = (
    "# Project overrides, written by hand.\n"
    "[run]\n"
    "max_attempts = 5  # keep this comment\n"
    "\n"
    "[checks]\n"
    "# an old note\n"
    "test = [\n"
    "  \"make test\",\n"
    "]\n"
    "lint = [\"ruff check .\"]\n"
    "\n"
    "# guard settings below\n"
    "[guard]\n"
    "rm_outside_repo = true\n"
)
HEAD = BEFORE[:BEFORE.index("[checks]")]
TAIL = BEFORE[BEFORE.index("\n# guard settings below"):]


def overrides(project: Path) -> Path:
    return project / ".factory" / "overrides.toml"


def write(project: Path, text: str) -> Path:
    path = overrides(project)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def set_checks(cli, project: Path, *args: str):
    return cli(project, "config", "set-checks", *args)


def test_other_content_is_byte_identical(cli, project):
    path = write(project, BEFORE)
    code, data, _ = set_checks(cli, project, "--test", "python3 -m pytest -q")
    text = path.read_bytes().decode("utf-8")
    assert code == 0 and data["changed"] is True
    assert text.startswith(HEAD) and text.endswith(TAIL)


def test_checks_table_holds_the_new_commands(cli, project):
    path = write(project, BEFORE)
    set_checks(cli, project, "--test", "python3 -m pytest -q", "--test", "npm test")
    doc = tomllib.loads(path.read_text(encoding="utf-8"))
    assert doc["checks"] == {"test": ["python3 -m pytest -q", "npm test"], "lint": ["ruff check ."]}


def test_what_else_the_table_sets_is_kept(cli, project):
    path = write(project, BEFORE.replace("[checks]\n", "[checks]\ntimeout_seconds = 1200\nwhole_suite = true\n"))
    set_checks(cli, project, "--test", "npm test")
    checks = tomllib.loads(path.read_text(encoding="utf-8"))["checks"]
    assert checks == {"test": ["npm test"], "lint": ["ruff check ."], "timeout_seconds": 1200, "whole_suite": True}


def test_flag_not_given_keeps_its_value(cli, project):
    write(project, BEFORE)
    _, data, _ = set_checks(cli, project, "--lint", "ruff format --check .")
    assert data["checks"] == {"test": ["make test"], "lint": ["ruff format --check ."]}


def test_idempotent(cli, project):
    path = write(project, BEFORE)
    set_checks(cli, project, "--test", "make test", "--lint", "ruff check .")
    first = path.read_bytes()
    code, data, _ = set_checks(cli, project, "--test", "make test", "--lint", "ruff check .")
    assert (code, data["changed"], path.read_bytes()) == (0, False, first)


def test_effective_config_sees_the_checks(cli, project):
    write(project, BEFORE)
    set_checks(cli, project, "--test", "pytest -q")
    _, data, _ = cli(project, "config", "get", "checks.test")
    assert data["value"] == ["pytest -q"]


def test_missing_file_is_created(cli, project):
    code, _, _ = set_checks(cli, project, "--test", "make test")
    assert code == 0
    assert overrides(project).read_text(encoding="utf-8") == '[checks]\ntest = ["make test"]\nlint = []\n'


def test_missing_table_is_appended_to_the_template(cli, project):
    path = write(project, OVERRIDES_TEMPLATE)
    set_checks(cli, project, "--test", "make test")
    text = path.read_text(encoding="utf-8")
    assert text == OVERRIDES_TEMPLATE + '\n[checks]\ntest = ["make test"]\nlint = []\n'


def test_crlf_file_keeps_its_line_endings(cli, project):
    path = write(project, BEFORE.replace("\n", "\r\n"))
    set_checks(cli, project, "--test", "make check")
    raw = path.read_bytes()
    assert raw.startswith(HEAD.replace("\n", "\r\n").encode()) and b"\n" not in raw.replace(b"\r\n", b"")


def test_special_characters_round_trip(cli, project):
    write(project, BEFORE)
    command = 'pytest -k "not slow" C:\\tmp'
    set_checks(cli, project, "--test", command)
    _, data, _ = cli(project, "config", "get", "checks.test")
    assert data["value"] == [command]


@pytest.mark.parametrize("command", ["", "   ", "*", " * ", ":*", "line one\nline two"])
def test_broad_or_empty_command_refused(cli, project, command):
    path = write(project, BEFORE)
    code, data, _ = set_checks(cli, project, "--test", command)
    assert (code, data["error"]["code"], path.read_text(encoding="utf-8")) == (1, "unsafe_permission", BEFORE)


def test_dotted_checks_keys_refused(cli, project):
    path = write(project, 'checks.test = ["make test"]\n')
    code, data, _ = set_checks(cli, project, "--test", "make check")
    assert (code, data["error"]["code"]) == (1, "unsupported_override")
    assert path.read_text(encoding="utf-8") == 'checks.test = ["make test"]\n'


def test_corrupt_overrides_refused(cli, project):
    write(project, "[checks\n")
    code, data, _ = set_checks(cli, project, "--test", "make test")
    assert (code, data["error"]["code"]) == (1, "corrupt_config")


@pytest.mark.parametrize("command", ["python3 -m pytest -q | tail -3", "npm test || true", "make lint; make test", "pytest -q &",
                                     "pytest -q 2>&1 |tee log", "(cd web && npm test); echo done"])
def test_a_command_whose_exit_code_is_not_its_runners_is_refused(cli, project, command: str):
    """Behind a pipe, || or ; the check can end green on a red run, and then it passes every ticket."""
    for key in ("--test", "--lint"):
        code, data, _ = set_checks(cli, project, key, command)
        assert code != 0 and data["error"]["code"] == "masked_exit" and "without that" in data["error"]["message"], data
    assert not overrides(project).exists()


@pytest.mark.parametrize("command", ["cd web && npm test", "python3 -m pytest -q 2>&1", "pytest -k 'a or b|c; d'", "(cd web && npm test)",
                                     "CI=1 npm test -- --coverage >/dev/null"])
def test_a_command_that_ends_with_its_runners_exit_code_is_recorded(cli, project, command: str):
    """The right commands that look alike: a folder first, a redirect, a | or ; inside quotes."""
    code, data, _ = set_checks(cli, project, "--test", command)
    assert code == 0 and data["checks"]["test"] == [command], data
