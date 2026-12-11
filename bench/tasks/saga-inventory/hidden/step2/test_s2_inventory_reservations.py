import datetime
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or Path.cwd()).resolve()
SCRIPT = ROOT / "inv.py"
FIXTURES = Path(__file__).parent / "fixtures"


class Cli:
    """Runs the CLI in a scratch directory with its data file under data/."""

    def __init__(self, tmp: Path):
        self.dir = tmp
        self.file = tmp / "data" / "inventory.json"
        self.file.parent.mkdir(exist_ok=True)

    def run(self, *args, env=None, ok=True, timeout=60):
        full = {**os.environ, "INV_FILE": str(self.file), **(env or {})}
        proc = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.dir, env=full,
                              capture_output=True, text=True, timeout=timeout)
        if ok:
            assert proc.returncode == 0, (args, proc.stdout, proc.stderr)
        return proc

    def out(self, *args, **kw):
        return self.run(*args, **kw).stdout.splitlines()

    def fail(self, *args, **kw):
        proc = self.run(*args, ok=False, **kw)
        assert proc.returncode == 1, (args, proc.returncode, proc.stdout, proc.stderr)
        assert proc.stderr.strip(), "expected a message on stderr"
        return proc

    def use_fixture(self, name):
        shutil.copy(FIXTURES / name, self.file)


@pytest.fixture
def inv(tmp_path):
    return Cli(tmp_path)


def test_reserve_prints_sequential_ids(inv):
    inv.run("add", "WIDGET", "10")
    assert inv.out("reserve", "WIDGET", "2") == ["R1"]
    assert inv.out("reserve", "WIDGET", "3", "--for", "acme") == ["R2"]


def test_available_subtracts_open_reservations(inv):
    inv.run("add", "WIDGET", "10")
    inv.run("reserve", "WIDGET", "4")
    assert inv.out("available", "WIDGET") == ["6"]
    assert inv.out("stock", "WIDGET") == ["10"]


def test_available_unknown_sku_is_zero(inv):
    assert inv.out("available", "NOPE") == ["0"]


def test_reserve_more_than_available_fails(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("reserve", "WIDGET", "4")
    assert "insufficient stock" in inv.fail("reserve", "WIDGET", "2").stderr
    assert inv.out("available", "WIDGET") == ["1"]
    assert inv.out("reservations") == ["R1 WIDGET 4 -"]


def test_remove_limited_to_available_stock(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("reserve", "WIDGET", "4")
    assert "insufficient stock" in inv.fail("remove", "WIDGET", "2").stderr
    inv.run("remove", "WIDGET", "1")
    assert inv.out("stock", "WIDGET") == ["4"]


def test_release_frees_stock(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("reserve", "WIDGET", "5")
    inv.run("release", "R1")
    assert inv.out("available", "WIDGET") == ["5"]
    assert inv.out("stock", "WIDGET") == ["5"]
    assert inv.out("reservations") == []


def test_fulfill_removes_stock_and_closes(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("reserve", "WIDGET", "3")
    inv.run("fulfill", "R1")
    assert inv.out("stock", "WIDGET") == ["2"]
    assert inv.out("available", "WIDGET") == ["2"]
    assert inv.out("reservations") == []


def test_fulfilled_stock_leaves_list(inv):
    inv.run("add", "WIDGET", "3")
    inv.run("add", "BOLT", "1")
    inv.run("reserve", "WIDGET", "3")
    assert inv.out("list") == ["BOLT 1", "WIDGET 3"]
    inv.run("fulfill", "R1")
    assert inv.out("list") == ["BOLT 1"]


def test_reservations_listing(inv):
    inv.run("add", "WIDGET", "10")
    inv.run("add", "BOLT", "10")
    inv.run("reserve", "WIDGET", "2", "--for", "acme")
    inv.run("reserve", "BOLT", "1")
    inv.run("reserve", "WIDGET", "1", "--for", "zed")
    assert inv.out("reservations") == ["R1 WIDGET 2 acme", "R2 BOLT 1 -", "R3 WIDGET 1 zed"]


def test_reservations_in_creation_order_past_nine(inv):
    inv.run("add", "WIDGET", "20")
    for _ in range(11):
        inv.run("reserve", "WIDGET", "1")
    assert [line.split()[0] for line in inv.out("reservations")] == [f"R{i}" for i in range(1, 12)]


def test_ids_never_reused(inv):
    inv.run("add", "WIDGET", "10")
    inv.run("reserve", "WIDGET", "1")
    inv.run("reserve", "WIDGET", "1")
    inv.run("release", "R2")
    assert inv.out("reserve", "WIDGET", "1") == ["R3"]
    inv.run("fulfill", "R3")
    assert inv.out("reserve", "WIDGET", "1") == ["R4"]


@pytest.mark.parametrize("command", ["release", "fulfill"])
def test_unknown_reservation_fails(inv, command):
    inv.run("add", "WIDGET", "10")
    inv.run("reserve", "WIDGET", "1")
    inv.fail(command, "R9")
    assert inv.out("reservations") == ["R1 WIDGET 1 -"]


@pytest.mark.parametrize("first,second", [("release", "release"), ("release", "fulfill"),
                                          ("fulfill", "fulfill"), ("fulfill", "release")])
def test_closed_reservation_fails(inv, first, second):
    inv.run("add", "WIDGET", "10")
    inv.run("reserve", "WIDGET", "4")
    inv.run(first, "R1")
    before = inv.out("stock", "WIDGET")
    inv.fail(second, "R1")
    assert inv.out("stock", "WIDGET") == before


def test_reserve_bad_quantity_fails(inv):
    inv.run("add", "WIDGET", "10")
    inv.fail("reserve", "WIDGET", "0")
    inv.fail("reserve", "WIDGET", "x")
    assert inv.out("reservations") == []


def test_old_file_has_no_reservations(inv):
    inv.use_fixture("v1_inventory.json")
    assert inv.out("reservations") == []
    assert inv.out("available", "BOLT") == ["40"]


def test_old_file_accepts_reservations(inv):
    inv.use_fixture("v1_inventory.json")
    assert inv.out("reserve", "NUT", "12", "--for", "acme") == ["R1"]
    assert "insufficient stock" in inv.fail("remove", "NUT", "1").stderr
    assert inv.out("list") == ["BOLT 40", "NUT 12", "WIDGET 5"]
