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


def rates(led, mapping, name="rates.json"):
    (led.dir / name).write_text(json.dumps(mapping))


def test_list_shows_code_for_foreign_entries_only(led):
    led.run("add", "-5", "Bread", "--date", "2024-03-01", "--currency", "EUR")
    led.run("add", "-7", "Milk", "--date", "2024-03-02")
    assert led.out("list") == ["1\t2024-03-01\t-5.00 EUR\tBread", "2\t2024-03-02\t-7.00\tMilk"]


def test_explicit_usd_is_shown_without_code(led):
    led.run("add", "-7", "Milk", "--date", "2024-03-02", "--currency", "USD")
    assert led.out("list") == ["1\t2024-03-02\t-7.00\tMilk"]


def test_list_needs_no_rates(led):
    led.run("add", "-500", "Sushi", "--date", "2024-03-01", "--currency", "JPY")
    assert led.out("list") == ["1\t2024-03-01\t-500.00 JPY\tSushi"]


def test_balance_converts_to_usd(led):
    rates(led, {"EUR": "1.10", "GBP": "1.25"})
    led.run("add", "-10", "a", "--date", "2024-03-01", "--currency", "EUR")
    led.run("add", "-100", "b", "--date", "2024-03-01", "--currency", "GBP")
    led.run("add", "200", "c", "--date", "2024-03-01")
    assert led.out("balance") == ["64.00"]


def test_balance_in_other_currency(led):
    rates(led, {"EUR": "1.10"})
    led.run("add", "11", "a", "--date", "2024-03-01")
    led.run("add", "5", "b", "--date", "2024-03-01", "--currency", "EUR")
    assert led.out("balance", "--in", "EUR") == ["15.00"]


def test_balance_in_rounds_final_total(led):
    rates(led, {"EUR": "1.10"})
    led.run("add", "230.15", "a", "--date", "2024-03-01")
    assert led.out("balance", "--in", "EUR") == ["209.23"]


def test_rounding_happens_only_on_the_total(led):
    rates(led, {"EUR": "1.5"})
    for _ in range(3):
        led.run("add", "0.01", "tip", "--date", "2024-03-01", "--currency", "EUR")
    assert led.out("balance") == ["0.05"]


def test_rounding_is_half_up(led):
    rates(led, {"EUR": "0.5"})
    led.run("add", "0.05", "x", "--date", "2024-03-01", "--currency", "EUR")
    assert led.out("balance") == ["0.03"]


def test_numeric_rates_in_file_are_accepted(led):
    rates(led, {"CHF": 2})
    led.run("add", "3", "x", "--date", "2024-03-01", "--currency", "CHF")
    assert led.out("balance") == ["6.00"]


def test_report_converts_per_category(led):
    rates(led, {"EUR": "1.10"})
    led.run("add", "-10", "a", "--date", "2024-03-01", "--currency", "EUR", "--category", "food")
    led.run("add", "-4", "b", "--date", "2024-03-01", "--category", "food")
    led.run("add", "-20", "c", "--date", "2024-03-01", "--currency", "EUR", "--category", "travel")
    assert led.out("report") == ["food\t-15.00", "travel\t-22.00"]


def test_report_in_other_currency(led):
    rates(led, {"EUR": "1.10"})
    led.run("add", "-11", "a", "--date", "2024-03-01", "--category", "food")
    led.run("add", "-2", "b", "--date", "2024-03-01", "--currency", "EUR", "--category", "food")
    assert led.out("report", "--in", "EUR") == ["food\t-12.00"]


def test_rates_file_from_environment(led):
    rates(led, {"EUR": "2"}, name="custom-rates.json")
    led.run("add", "1", "x", "--date", "2024-03-01", "--currency", "EUR")
    assert led.out("balance", env={"LEDGER_RATES": str(led.dir / "custom-rates.json")}) == ["2.00"]


def test_missing_rate_names_currency(led):
    rates(led, {"EUR": "1.10"})
    led.run("add", "-500", "Sushi", "--date", "2024-03-01", "--currency", "JPY")
    assert "JPY" in led.fail("balance").stderr


def test_missing_target_rate_names_currency(led):
    led.run("add", "1", "x", "--date", "2024-03-01")
    assert "SEK" in led.fail("balance", "--in", "SEK").stderr


def test_missing_rate_in_report_fails(led):
    led.run("add", "-1", "x", "--date", "2024-03-01", "--currency", "NOK", "--category", "a")
    assert "NOK" in led.fail("report").stderr


def test_usd_only_ledger_needs_no_rates_file(led):
    led.run("add", "1.50", "x", "--date", "2024-03-01")
    assert led.out("balance") == ["1.50"]
    assert led.out("report") == ["uncategorized\t1.50"]


def test_category_filter_still_works_with_currency(led):
    led.run("add", "-5", "Bread", "--date", "2024-03-01", "--currency", "EUR", "--category", "food")
    led.run("add", "-6", "Bus", "--date", "2024-03-01", "--category", "travel")
    assert led.out("list", "--category", "food") == ["1\t2024-03-01\t-5.00 EUR\tBread"]


def test_old_ledger_entries_are_usd(led):
    led.use_fixture("v2_ledger.json")
    rates(led, {"EUR": "1.25"})
    assert led.out("balance") == ["407.15"]
    assert led.out("balance", "--in", "EUR") == ["325.72"]


def test_old_ledger_report_and_list_unchanged(led):
    led.use_fixture("v2_ledger.json")
    assert led.out("report") == ["food\t-180.35", "housing\t-900.00", "uncategorized\t1487.50"]
    assert led.out("list")[0] == "2\t2024-02-28\t1500.00\tSalary"
    assert all(" " not in line.split("\t")[2] for line in led.out("list"))


def test_old_ledger_accepts_foreign_entries(led):
    led.use_fixture("v2_ledger.json")
    rates(led, {"EUR": "1.10"})
    assert led.out("add", "-10", "Wine", "--date", "2024-03-20", "--currency", "EUR", "--category", "food") == ["added 9"]
    assert led.out("report")[0] == "food\t-191.35"
