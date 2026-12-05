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


def test_history_lists_changes_as_typed(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("reserve", "WIDGET", "2", "--for", "acme")
    inv.run("add", "BOLT", "3", "--location", "east")
    assert inv.out("history") == ["1 add WIDGET 5", "2 reserve WIDGET 2 --for acme", "3 add BOLT 3 --location east"]


def test_queries_and_failures_are_not_recorded(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("stock", "WIDGET")
    inv.run("list")
    inv.fail("remove", "WIDGET", "9")
    inv.fail("release", "R7")
    inv.run("transfer", "WIDGET", "1", "main", "east")
    assert inv.out("history") == ["1 add WIDGET 5", "2 transfer WIDGET 1 main east"]


def test_every_change_kind_is_recorded(inv):
    inv.run("add", "W", "9")
    inv.run("remove", "W", "1")
    inv.run("reserve", "W", "2")
    inv.run("reserve", "W", "2")
    inv.run("release", "R1")
    inv.run("fulfill", "R2")
    inv.run("transfer", "W", "1", "main", "east")
    assert [line.split()[1] for line in inv.out("history")] == [
        "add", "remove", "reserve", "reserve", "release", "fulfill", "transfer"]


def test_empty_history(inv):
    assert inv.out("history") == []


def test_undo_latest_add(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("add", "WIDGET", "3")
    assert inv.out("undo") == ["undone 2"]
    assert inv.out("stock", "WIDGET") == ["5"]
    assert inv.out("history") == ["1 add WIDGET 5"]


def test_undo_repeatedly(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("add", "WIDGET", "3")
    inv.run("undo")
    assert inv.out("undo") == ["undone 1"]
    assert inv.out("stock", "WIDGET") == ["0"]
    assert inv.out("history") == []


def test_undo_with_nothing_left_fails(inv):
    inv.fail("undo")
    inv.run("add", "WIDGET", "5")
    inv.run("undo")
    inv.fail("undo")


def test_numbers_are_never_reused(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("add", "WIDGET", "3")
    inv.run("undo")
    inv.run("add", "BOLT", "1")
    assert inv.out("history") == ["1 add WIDGET 5", "3 add BOLT 1"]


def test_undo_remove_restores_stock(inv):
    inv.run("add", "WIDGET", "5", "--location", "east")
    inv.run("remove", "WIDGET", "4", "--location", "east")
    inv.run("undo")
    assert inv.out("list", "--by-location") == ["WIDGET east 5"]


def test_undo_reserve_frees_stock(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("reserve", "WIDGET", "5")
    inv.run("undo")
    assert inv.out("available", "WIDGET") == ["5"]
    assert inv.out("reservations") == []
    inv.fail("release", "R1")
    assert inv.out("reserve", "WIDGET", "1") == ["R2"]


def test_undo_release_reopens_reservation(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("reserve", "WIDGET", "3", "--for", "acme")
    inv.run("release", "R1")
    inv.run("undo")
    assert inv.out("reservations") == ["R1 WIDGET 3 acme"]
    assert inv.out("available", "WIDGET") == ["2"]


def test_undo_fulfill_restores_stock_and_reservation(inv):
    inv.run("add", "WIDGET", "5", "--location", "east")
    inv.run("reserve", "WIDGET", "3", "--location", "east")
    inv.run("fulfill", "R1")
    inv.run("undo")
    assert inv.out("stock", "WIDGET", "--location", "east") == ["5"]
    assert inv.out("reservations") == ["R1 WIDGET 3 -"]


def test_undo_transfer_moves_back(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("transfer", "WIDGET", "2", "main", "east")
    inv.run("undo")
    assert inv.out("list", "--by-location") == ["WIDGET main 5"]


def test_undo_specific_earlier_change(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("add", "BOLT", "7")
    inv.run("add", "NUT", "2")
    assert inv.out("undo", "2") == ["undone 2"]
    assert inv.out("list") == ["NUT 2", "WIDGET 5"]
    assert inv.out("history") == ["1 add WIDGET 5", "3 add NUT 2"]


def test_undo_earlier_change_keeps_later_ones(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("add", "WIDGET", "10")
    inv.run("reserve", "WIDGET", "4")
    inv.run("undo", "2")
    assert inv.out("stock", "WIDGET") == ["5"]
    assert inv.out("reservations") == ["R1 WIDGET 4 -"]


def test_undo_of_reserved_add_is_refused(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("add", "WIDGET", "3")
    inv.run("reserve", "WIDGET", "6")
    inv.fail("undo", "2")
    inv.fail("undo", "1")
    assert inv.out("stock", "WIDGET") == ["8"]
    assert inv.out("history") == ["1 add WIDGET 5", "2 add WIDGET 3", "3 reserve WIDGET 6"]


def test_undo_reserve_after_fulfill_is_refused(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("reserve", "WIDGET", "2")
    inv.run("fulfill", "R1")
    inv.fail("undo", "2")
    assert inv.out("stock", "WIDGET") == ["3"]
    assert len(inv.out("history")) == 3


def test_undo_release_refused_when_stock_since_used(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("reserve", "WIDGET", "4")
    inv.run("release", "R1")
    inv.run("remove", "WIDGET", "3")
    inv.fail("undo", "3")
    assert inv.out("reservations") == []
    assert inv.out("stock", "WIDGET") == ["2"]


def test_undo_transfer_refused_when_target_stock_used(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("transfer", "WIDGET", "3", "main", "east")
    inv.run("reserve", "WIDGET", "2", "--location", "east")
    inv.fail("undo", "2")
    assert inv.out("list", "--by-location") == ["WIDGET east 3", "WIDGET main 2"]


def test_undo_add_refused_when_stock_since_removed(inv):
    inv.run("add", "WIDGET", "5")
    inv.run("remove", "WIDGET", "4")
    inv.fail("undo", "1")
    assert inv.out("stock", "WIDGET") == ["1"]


def test_undo_unknown_number_fails(inv):
    inv.run("add", "WIDGET", "5")
    inv.fail("undo", "7")
    inv.run("undo", "1")
    inv.fail("undo", "1")


def test_old_file_has_empty_history(inv):
    inv.use_fixture("v3_inventory.json")
    assert inv.out("history") == []
    inv.fail("undo")
    assert inv.out("list") == ["BOLT 50", "GEAR 4", "NUT 12", "WIDGET 3"]


def test_old_file_changes_can_be_undone(inv):
    inv.use_fixture("v3_inventory.json")
    assert inv.out("reserve", "BOLT", "10", "--location", "west") == ["R7"]
    inv.run("fulfill", "R4")
    assert inv.out("history") == ["1 reserve BOLT 10 --location west", "2 fulfill R4"]
    inv.run("undo", "1")
    assert inv.out("reservations") == ["R6 BOLT 8 kim"]
    inv.run("undo")
    assert inv.out("reservations") == ["R4 BOLT 5 zed", "R6 BOLT 8 kim"]
    assert inv.out("list", "--by-location") == ["BOLT east 20", "BOLT main 20", "BOLT west 10", "GEAR west 4",
                                                "NUT main 12", "WIDGET main 3"]
