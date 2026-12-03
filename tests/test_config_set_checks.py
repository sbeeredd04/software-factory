"""`factory config set-checks`: rewrites only [checks] in .factory/overrides.toml (SPINE AD-5)."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from factory_cli import settings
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


def test_set_checks_writes_types_only_when_given(project, cli):
    code, data, _ = cli(project, "config", "set-checks", "--test", "python3 -m pytest -q")
    assert code == 0 and "types" not in data["checks"]
    code, data, _ = cli(project, "config", "set-checks", "--types", "mypy .")
    assert code == 0 and data["checks"]["types"] == ["mypy ."]
    _, data, _ = cli(project, "config", "get", "checks.types")
    assert data["value"] == ["mypy ."]


def test_default_types_is_empty(project, cli):
    _, data, _ = cli(project, "config", "get", "checks.types")
    assert data["value"] == []


def test_setup_allows_the_types_command():
    cfg = {"checks": {"test": [], "lint": [], "types": ["mypy ."]}, "permissions": {}}
    assert "Bash(mypy .)" in settings.project_allow(cfg, {"allow": []})
