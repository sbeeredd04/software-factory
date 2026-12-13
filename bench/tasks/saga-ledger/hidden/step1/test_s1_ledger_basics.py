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


def test_add_prints_sequential_ids(led):
    assert led.out("add", "5", "Lunch", "--date", "2024-03-05") == ["added 1"]
    assert led.out("add", "7", "Dinner", "--date", "2024-03-05") == ["added 2"]


def test_list_is_tab_separated_with_two_decimals(led):
    led.run("add", "5", "Lunch", "--date", "2024-03-05")
    assert led.out("list") == ["1\t2024-03-05\t5.00\tLunch"]


def test_negative_amount_is_not_an_option(led):
    led.run("add", "-12.50", "Coffee", "--date", "2024-03-05")
    assert led.out("list") == ["1\t2024-03-05\t-12.50\tCoffee"]


def test_multi_word_description_from_several_args(led):
    led.run("add", "3", "Lunch", "with", "Bob", "--date", "2024-03-05")
    assert led.out("list") == ["1\t2024-03-05\t3.00\tLunch with Bob"]


def test_description_given_as_one_arg(led):
    led.run("add", "3", "Lunch with Bob", "--date", "2024-03-05")
    assert led.out("list")[0].split("\t")[3] == "Lunch with Bob"


def test_date_defaults_to_today(led):
    led.run("add", "1", "Gum")
    assert led.out("list")[0].split("\t")[1] == datetime.date.today().isoformat()


def test_list_sorted_by_date_then_id(led):
    led.run("add", "1", "c", "--date", "2024-05-01")
    led.run("add", "2", "a", "--date", "2024-01-01")
    led.run("add", "3", "b", "--date", "2024-05-01")
    assert [line.split("\t")[0] for line in led.out("list")] == ["2", "1", "3"]


def test_list_empty_ledger_prints_nothing(led):
    assert led.out("list") == []


def test_balance_uses_exact_decimals(led):
    led.run("add", "0.10", "a", "--date", "2024-01-01")
    led.run("add", "0.20", "b", "--date", "2024-01-01")
    assert led.out("balance") == ["0.30"]


def test_balance_with_negative_entries(led):
    led.run("add", "100", "pay", "--date", "2024-01-01")
    led.run("add", "-12.50", "food", "--date", "2024-01-02")
    led.run("add", "-0.75", "gum", "--date", "2024-01-03")
    assert led.out("balance") == ["86.75"]


def test_balance_of_empty_ledger(led):
    assert led.out("balance") == ["0.00"]


def test_large_amounts_keep_cents(led):
    led.run("add", "12345678.91", "a", "--date", "2024-01-01")
    led.run("add", "0.09", "b", "--date", "2024-01-01")
    assert led.out("balance") == ["12345679.00"]


def test_delete_removes_entry(led):
    led.run("add", "1", "a", "--date", "2024-01-01")
    led.run("add", "2", "b", "--date", "2024-01-02")
    led.run("delete", "1")
    assert led.out("list") == ["2\t2024-01-02\t2.00\tb"]
    assert led.out("balance") == ["2.00"]


def test_delete_unknown_id_fails_without_change(led):
    led.run("add", "1", "a", "--date", "2024-01-01")
    led.fail("delete", "9")
    assert led.out("list") == ["1\t2024-01-01\t1.00\ta"]


@pytest.mark.parametrize("bad", ["abc", "1.234", "1.2.3", "", "12abc"])
def test_invalid_amount_rejected(led, bad):
    led.fail("add", bad, "x", "--date", "2024-01-01")
    assert led.out("list") == []


@pytest.mark.parametrize("bad", ["2024-13-01", "03/05/2024", "2024-02-30"])
def test_invalid_date_rejected(led, bad):
    led.fail("add", "1", "x", "--date", bad)
    assert led.out("list") == []


def test_default_file_is_ledger_json_in_cwd(tmp_path):
    env = {k: v for k, v in os.environ.items() if k != "LEDGER_FILE"}
    proc = subprocess.run([sys.executable, str(SCRIPT), "add", "4", "x", "--date", "2024-01-01"], cwd=tmp_path,
                          env=env, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert (tmp_path / "ledger.json").exists()


def test_reads_existing_ledger_file(led):
    led.use_fixture("v1_ledger.json")
    assert led.out("list") == [
        "2\t2024-02-28\t1500.00\tSalary",
        "1\t2024-03-01\t-12.50\tCoffee",
        "5\t2024-03-03\t-80.25\tGroceries for the week",
    ]
    assert led.out("balance") == ["1407.25"]


def test_new_id_follows_largest_existing_id(led):
    led.use_fixture("v1_ledger.json")
    assert led.out("add", "1", "x", "--date", "2024-04-01") == ["added 6"]
