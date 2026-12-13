import datetime
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or Path.cwd()).resolve()
SCRIPT = ROOT / "ledger.py"
FIXTURES = Path(__file__).parent / "fixtures"


class Cli:
    """Runs the CLI in a scratch directory with its data file under data/."""

    def __init__(self, tmp: Path):
        self.dir = tmp
        self.file = tmp / "data" / "ledger.json"
        self.file.parent.mkdir(exist_ok=True)

    def run(self, *args, env=None, ok=True, timeout=60):
        full = {**os.environ, "LEDGER_FILE": str(self.file), **(env or {})}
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
def led(tmp_path):
    return Cli(tmp_path)


def seed(led):
    led.run("add", "-40", "Dinner out", "--date", "2024-03-04", "--category", "Food")
    led.run("add", "-900", "Rent", "--date", "2024-03-01", "--category", "housing")
    led.run("add", "2000", "Salary", "--date", "2024-02-28")
    led.run("add", "-12.25", "Snacks", "--date", "2024-03-05", "--category", "FOOD")


def test_list_format_unchanged_with_categories(led):
    seed(led)
    assert led.out("list") == [
        "3\t2024-02-28\t2000.00\tSalary",
        "2\t2024-03-01\t-900.00\tRent",
        "1\t2024-03-04\t-40.00\tDinner out",
        "4\t2024-03-05\t-12.25\tSnacks",
    ]


def test_list_filters_by_category(led):
    seed(led)
    assert led.out("list", "--category", "food") == ["1\t2024-03-04\t-40.00\tDinner out", "4\t2024-03-05\t-12.25\tSnacks"]


def test_list_category_filter_is_case_insensitive(led):
    seed(led)
    assert led.out("list", "--category", "HoUsInG") == ["2\t2024-03-01\t-900.00\tRent"]


def test_default_category_is_uncategorized(led):
    seed(led)
    assert led.out("list", "--category", "uncategorized") == ["3\t2024-02-28\t2000.00\tSalary"]


def test_list_unknown_category_is_empty(led):
    seed(led)
    assert led.out("list", "--category", "travel") == []


def test_report_totals_per_category_sorted(led):
    seed(led)
    assert led.out("report") == ["food\t-52.25", "housing\t-900.00", "uncategorized\t2000.00"]


def test_report_sorts_lowercased_names(led):
    led.run("add", "1", "a", "--date", "2024-01-01", "--category", "Zeta")
    led.run("add", "2", "b", "--date", "2024-01-01", "--category", "alpha")
    led.run("add", "3", "c", "--date", "2024-01-01", "--category", "Beta")
    assert [line.split("\t")[0] for line in led.out("report")] == ["alpha", "beta", "zeta"]


def test_report_zero_total_has_no_sign(led):
    led.run("add", "10", "refund", "--date", "2024-01-01", "--category", "misc")
    led.run("add", "-10", "buy", "--date", "2024-01-02", "--category", "misc")
    assert led.out("report") == ["misc\t0.00"]


def test_report_of_empty_ledger_is_empty(led):
    assert led.out("report") == []


def test_report_uses_exact_decimals(led):
    led.run("add", "0.10", "a", "--date", "2024-01-01", "--category", "x")
    led.run("add", "0.20", "b", "--date", "2024-01-01", "--category", "x")
    assert led.out("report") == ["x\t0.30"]


def test_recategorize_moves_entry(led):
    seed(led)
    led.run("recategorize", "3", "Income")
    assert led.out("report") == ["food\t-52.25", "housing\t-900.00", "income\t2000.00"]
    assert led.out("list", "--category", "income") == ["3\t2024-02-28\t2000.00\tSalary"]


def test_recategorize_unknown_id_fails(led):
    seed(led)
    led.fail("recategorize", "99", "food")
    assert led.out("report") == ["food\t-52.25", "housing\t-900.00", "uncategorized\t2000.00"]


def test_delete_updates_report(led):
    seed(led)
    led.run("delete", "2")
    assert led.out("report") == ["food\t-52.25", "uncategorized\t2000.00"]


def test_balance_unaffected_by_categories(led):
    seed(led)
    assert led.out("balance") == ["1047.75"]


def test_old_ledger_entries_are_uncategorized(led):
    led.use_fixture("v1_ledger.json")
    assert led.out("report") == ["uncategorized\t1407.25"]
    assert len(led.out("list", "--category", "uncategorized")) == 3


def test_old_ledger_list_unchanged(led):
    led.use_fixture("v1_ledger.json")
    assert led.out("list") == [
        "2\t2024-02-28\t1500.00\tSalary",
        "1\t2024-03-01\t-12.50\tCoffee",
        "5\t2024-03-03\t-80.25\tGroceries for the week",
    ]


def test_old_ledger_can_be_recategorized_and_extended(led):
    led.use_fixture("v1_ledger.json")
    led.run("recategorize", "5", "Food")
    assert led.out("add", "-4", "Tea", "--date", "2024-03-09", "--category", "food") == ["added 6"]
    assert led.out("report") == ["food\t-84.25", "uncategorized\t1487.50"]
