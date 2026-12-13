"""Shared test helpers.

Areas of the system (the ids used in @pytest.mark.feature):

    S01  units, sizes, street rates, work orders
    S02  tenants, contacts, notes, merging
    S03  leases: move-in, move-out, proration, promotions, protection plans, rent increases
    S04  monthly billing and invoices
    S05  payments, credit, refunds, balances and statements
    S06  late fees and fee waivers
    S07  the gate keypad and vendor codes
    S08  collections: delinquency, letters, write-offs, payment plans, auctions
    S09  waitlists, leads and referrals
    S10  reports
    S11  storage: schema, the data/ database, imports, exports and backups
    S12  operations: shop, staff, keys, inspections, incidents, nightly jobs
"""
from __future__ import annotations

import contextlib
import io
import shlex
import shutil
from dataclasses import dataclass
from pathlib import Path

import pytest

from lockbay import cli

REPO = Path(__file__).resolve().parents[1]
FIXTURE_DB = REPO / "data" / "lockbay.db"

# A small facility on a fresh database: four units and three tenants, all added on 2026-01-01.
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
    """Runs commands in-process against one database file."""

    def __init__(self, db: Path, tmp: Path) -> None:
        self.db = db
        self.tmp = tmp

    def run(self, command: str) -> Result:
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
        assert result.code == 0, f"{command}: {result.err}"
        return result.out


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
    """A copy of data/lockbay.db."""
    shutil.copyfile(FIXTURE_DB, tmp_path / "test.db")
    return Lockbay(tmp_path / "test.db", tmp_path)


def check_case(request, setup, steps, command, code, expected) -> None:
    lockbay = request.getfixturevalue(setup)
    for step in steps:
        lockbay.ok(step)
    result = lockbay.run(command)
    assert result.code == code, result.err
    if code == 0:
        assert result.out == expected
    else:
        assert result.out == []
        assert result.err == expected
