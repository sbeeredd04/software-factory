"""Helpers for the hidden tests of backlog B1. They drive the program only through its command
line entry point, lockbay.cli.main, on a database file in a temp directory."""
from __future__ import annotations

import contextlib
import io
import shlex
import shutil
from dataclasses import dataclass
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
# A frozen copy of repo/data/lockbay.db as shipped with the seed (schema step 3).
FIXTURE_DB = HERE / "lockbay_fixture.db"

DESK = [
    "add-unit A101 5x5 45 --on 2026-01-01",
    "add-unit A102 5x10 89 --on 2026-01-01",
    "add-unit B201 10x10 139 --climate --on 2026-01-01",
    "add-unit C301 10x20 210 --on 2026-01-01",
    "add-tenant ann 'Ann Archer' --email ann@example.com --phone 555-0101 --on 2026-01-01",
    "add-tenant bob 'Bob Baker' --email bob@example.com --on 2026-01-01",
    "add-tenant cy 'Cy Cole' --email cy@example.com --phone 555-0103 --on 2026-01-01",
]


@dataclass
class Result:
    code: int
    out: list[str]
    err: str


class Lockbay:
    def __init__(self, db: Path, tmp: Path) -> None:
        self.db = db
        self.tmp = tmp

    def run(self, command: str) -> Result:
        from lockbay import cli

        argv = [part.replace("{tmp}", str(self.tmp)) for part in shlex.split(command)]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = cli.main(["--db", str(self.db), *argv])
            except SystemExit as exc:
                code = exc.code
        lines = [line.replace(str(self.tmp), "{tmp}") for line in out.getvalue().splitlines()]
        errors = err.getvalue().strip().splitlines()
        return Result(code, lines, errors[-1].replace(str(self.tmp), "{tmp}") if errors else "")

    def ok(self, command: str) -> list[str]:
        result = self.run(command)
        assert result.code == 0, f"{command}: exit {result.code}: {result.err}"
        return result.out

    def fails(self, command: str, code: int) -> str:
        result = self.run(command)
        assert result.code == code, f"{command}: exit {result.code}, wanted {code}: {result.out} {result.err}"
        assert result.out == []
        return result.err


@pytest.fixture(scope="session")
def desk_template(tmp_path_factory) -> Path:
    tmp = tmp_path_factory.mktemp("desk")
    lockbay = Lockbay(tmp / "desk.db", tmp)
    for command in DESK:
        lockbay.ok(command)
    return lockbay.db


@pytest.fixture
def empty(tmp_path) -> Lockbay:
    return Lockbay(tmp_path / "test.db", tmp_path)


@pytest.fixture
def desk(tmp_path, desk_template) -> Lockbay:
    shutil.copyfile(desk_template, tmp_path / "test.db")
    return Lockbay(tmp_path / "test.db", tmp_path)


@pytest.fixture
def fixture(tmp_path) -> Lockbay:
    shutil.copyfile(FIXTURE_DB, tmp_path / "test.db")
    return Lockbay(tmp_path / "test.db", tmp_path)


def run_case(lockbay: Lockbay, steps, command, code, expected) -> None:
    for step in steps:
        lockbay.ok(step)
    result = lockbay.run(command)
    assert result.code == code, result.err
    if code == 0:
        assert result.out == expected
    else:
        assert result.out == []
        assert result.err == expected


@pytest.fixture
def case(request):
    """case(setup, steps, command, code, expected): a golden case on a fresh database."""
    def check(setup, steps, command, code, expected):
        run_case(request.getfixturevalue(setup), steps, command, code, expected)
    return check
