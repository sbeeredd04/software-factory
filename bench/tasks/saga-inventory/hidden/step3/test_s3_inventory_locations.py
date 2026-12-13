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


def test_add_defaults_to_main(inv):
    inv.run("add", "BOLT", "5")
    assert inv.out("list", "--by-location") == ["BOLT main 5"]


def test_stock_totals_across_locations(inv):
    inv.run("add", "BOLT", "5")
    inv.run("add", "BOLT", "7", "--location", "east")
    assert inv.out("stock", "BOLT") == ["12"]
    assert inv.out("stock", "BOLT", "--location", "east") == ["7"]
    assert inv.out("stock", "BOLT", "--location", "main") == ["5"]


def test_stock_at_unknown_location_is_zero(inv):
    inv.run("add", "BOLT", "5")
    assert inv.out("stock", "BOLT", "--location", "mars") == ["0"]


def test_list_totals_by_default(inv):
    inv.run("add", "BOLT", "5", "--location", "east")
    inv.run("add", "BOLT", "1", "--location", "west")
    inv.run("add", "NUT", "2")
    assert inv.out("list") == ["BOLT 6", "NUT 2"]


def test_list_for_one_location(inv):
    inv.run("add", "BOLT", "5", "--location", "east")
    inv.run("add", "NUT", "2")
    assert inv.out("list", "--location", "east") == ["BOLT 5"]
    assert inv.out("list", "--location", "main") == ["NUT 2"]


def test_list_by_location_sorted(inv):
    inv.run("add", "NUT", "2", "--location", "west")
    inv.run("add", "BOLT", "1", "--location", "west")
    inv.run("add", "BOLT", "3", "--location", "east")
    inv.run("add", "NUT", "4")
    assert inv.out("list", "--by-location") == ["BOLT east 3", "BOLT west 1", "NUT main 4", "NUT west 2"]


def test_remove_from_location(inv):
    inv.run("add", "BOLT", "5", "--location", "east")
    inv.run("add", "BOLT", "5")
    inv.run("remove", "BOLT", "4", "--location", "east")
    assert inv.out("list", "--by-location") == ["BOLT east 1", "BOLT main 5"]


def test_remove_defaults_to_main_only(inv):
    inv.run("add", "BOLT", "5", "--location", "east")
    assert "insufficient stock" in inv.fail("remove", "BOLT", "1").stderr
    assert inv.out("stock", "BOLT") == ["5"]


def test_transfer_moves_stock(inv):
    inv.run("add", "BOLT", "10")
    inv.run("transfer", "BOLT", "4", "main", "east")
    assert inv.out("list", "--by-location") == ["BOLT east 4", "BOLT main 6"]
    assert inv.out("stock", "BOLT") == ["10"]


def test_transfer_limited_to_available(inv):
    inv.run("add", "BOLT", "10")
    inv.run("reserve", "BOLT", "8")
    assert "insufficient stock" in inv.fail("transfer", "BOLT", "3", "main", "east").stderr
    inv.run("transfer", "BOLT", "2", "main", "east")
    assert inv.out("available", "BOLT", "--location", "main") == ["0"]


def test_transfer_from_empty_location_fails(inv):
    inv.run("add", "BOLT", "10")
    inv.fail("transfer", "BOLT", "1", "east", "main")
    assert inv.out("list", "--by-location") == ["BOLT main 10"]


def test_reserve_at_location(inv):
    inv.run("add", "BOLT", "10", "--location", "east")
    inv.run("add", "BOLT", "1")
    assert inv.out("reserve", "BOLT", "6", "--location", "east") == ["R1"]
    assert inv.out("available", "BOLT", "--location", "east") == ["4"]
    assert inv.out("available", "BOLT") == ["5"]


def test_reserve_cannot_use_other_locations(inv):
    inv.run("add", "BOLT", "10", "--location", "east")
    assert "insufficient stock" in inv.fail("reserve", "BOLT", "1").stderr


def test_fulfill_takes_from_reservation_location(inv):
    inv.run("add", "BOLT", "10", "--location", "east")
    inv.run("add", "BOLT", "10")
    inv.run("reserve", "BOLT", "3", "--location", "east")
    inv.run("fulfill", "R1")
    assert inv.out("list", "--by-location") == ["BOLT east 7", "BOLT main 10"]


def test_reservations_output_unchanged(inv):
    inv.run("add", "BOLT", "10", "--location", "east")
    inv.run("reserve", "BOLT", "3", "--location", "east", "--for", "acme")
    assert inv.out("reservations") == ["R1 BOLT 3 acme"]


def test_step2_file_loads_into_main(inv):
    inv.use_fixture("v2_inventory.json")
    assert inv.out("list", "--by-location") == ["BOLT main 30", "NUT main 12", "WIDGET main 5"]
    assert inv.out("reservations") == ["R1 WIDGET 2 acme", "R4 BOLT 5 zed"]
    assert inv.out("available", "BOLT", "--location", "main") == ["25"]


def test_step2_file_reservations_fulfill_from_main(inv):
    inv.use_fixture("v2_inventory.json")
    inv.run("add", "WIDGET", "9", "--location", "east")
    inv.run("fulfill", "R1")
    assert inv.out("list", "--by-location") == ["BOLT main 30", "NUT main 12", "WIDGET east 9", "WIDGET main 3"]


def test_step2_file_keeps_ids_and_remove_rules(inv):
    inv.use_fixture("v2_inventory.json")
    assert inv.out("reserve", "NUT", "2") == ["R6"]
    assert "insufficient stock" in inv.fail("remove", "BOLT", "26").stderr
    inv.run("transfer", "BOLT", "25", "main", "east")
    assert inv.out("stock", "BOLT") == ["30"]


def test_step1_file_loads_into_main(inv):
    inv.file.write_text(json.dumps({"stock": {"WIDGET": 5, "BOLT": 0}}))
    assert inv.out("list", "--by-location") == ["WIDGET main 5"]
    inv.run("transfer", "WIDGET", "2", "main", "east")
    assert inv.out("list") == ["WIDGET 5"]
