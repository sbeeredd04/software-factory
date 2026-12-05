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


def test_add_then_stock(inv):
    inv.run("add", "WIDGET", "5")
    assert inv.out("stock", "WIDGET") == ["5"]


def test_add_accumulates(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("add", "WIDGET", "7")
    assert inv.out("stock", "WIDGET") == ["12"]


def test_unknown_sku_has_zero_stock(inv):
    assert inv.out("stock", "NOPE") == ["0"]


def test_skus_are_case_sensitive(inv):
    inv.run("add", "widget", "1")
    inv.run("add", "WIDGET", "2")
    assert inv.out("stock", "widget") == ["1"]
    assert inv.out("stock", "WIDGET") == ["2"]


def test_remove_reduces_stock(inv):
    inv.run("add", "BOLT", "10")
    inv.run("remove", "BOLT", "4")
    assert inv.out("stock", "BOLT") == ["6"]


def test_remove_everything(inv):
    inv.run("add", "BOLT", "3")
    inv.run("remove", "BOLT", "3")
    assert inv.out("stock", "BOLT") == ["0"]


def test_remove_too_much_fails_without_change(inv):
    inv.run("add", "BOLT", "3")
    proc = inv.fail("remove", "BOLT", "4")
    assert "insufficient stock" in proc.stderr
    assert inv.out("stock", "BOLT") == ["3"]


def test_remove_unknown_sku_fails(inv):
    assert "insufficient stock" in inv.fail("remove", "GHOST", "1").stderr


@pytest.mark.parametrize("bad", ["0", "-2", "1.5", "abc", "two"])
def test_bad_quantity_rejected(inv, bad):
    inv.run("add", "NUT", "2")
    inv.fail("add", "NUT", bad)
    inv.fail("remove", "NUT", bad)
    assert inv.out("stock", "NUT") == ["2"]


def test_list_sorted_by_sku(inv):
    inv.run("add", "NUT", "1")
    inv.run("add", "BOLT", "2")
    inv.run("add", "WIDGET", "3")
    inv.run("add", "ANCHOR", "4")
    assert inv.out("list") == ["ANCHOR 4", "BOLT 2", "NUT 1", "WIDGET 3"]


def test_list_hides_empty_skus(inv):
    inv.run("add", "BOLT", "2")
    inv.run("add", "NUT", "2")
    inv.run("remove", "BOLT", "2")
    assert inv.out("list") == ["NUT 2"]


def test_list_of_empty_inventory(inv):
    assert inv.out("list") == []


def test_large_quantities(inv):
    inv.run("add", "SAND", "1000000000000")
    inv.run("add", "SAND", "1")
    assert inv.out("stock", "SAND") == ["1000000000001"]


def test_default_file_in_cwd(tmp_path):
    env = {k: v for k, v in os.environ.items() if k != "INV_FILE"}
    proc = subprocess.run([sys.executable, str(SCRIPT), "add", "X", "1"], cwd=tmp_path, env=env,
                          capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert (tmp_path / "inventory.json").exists()


def test_reads_existing_file(inv):
    inv.use_fixture("v1_inventory.json")
    assert inv.out("list") == ["BOLT 40", "NUT 12", "WIDGET 5"]
    assert inv.out("stock", "GEAR") == ["0"]


def test_existing_file_accepts_changes(inv):
    inv.use_fixture("v1_inventory.json")
    inv.run("remove", "WIDGET", "5")
    inv.run("add", "GEAR", "2")
    assert inv.out("list") == ["BOLT 40", "GEAR 2", "NUT 12"]
