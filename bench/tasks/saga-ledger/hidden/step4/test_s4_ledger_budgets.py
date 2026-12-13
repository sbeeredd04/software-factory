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


def rates(led, mapping):
    (led.dir / "rates.json").write_text(json.dumps(mapping))


def spend(led, amount, date, category="food", *extra):
    led.run("add", amount, "x", "--date", date, "--category", category, *extra)


def status(led, month):
    return led.out("budget", "status", "--month", month)


def test_status_for_first_month(led):
    led.run("budget", "set", "food", "300", "--from", "2024-03")
    spend(led, "-50", "2024-03-02")
    spend(led, "-25.50", "2024-03-20")
    assert status(led, "2024-03") == ["food\t300.00\t75.50\t224.50"]


def test_leftover_rolls_into_next_month(led):
    led.run("budget", "set", "food", "300", "--from", "2024-03")
    spend(led, "-75.50", "2024-03-02")
    spend(led, "-100", "2024-04-11")
    assert status(led, "2024-04") == ["food\t524.50\t100.00\t424.50"]


def test_overspending_reduces_next_month(led):
    led.run("budget", "set", "fun", "100", "--from", "2024-01")
    spend(led, "-180", "2024-01-15", "fun")
    assert status(led, "2024-01") == ["fun\t100.00\t180.00\t-80.00"]
    assert status(led, "2024-02") == ["fun\t20.00\t0.00\t20.00"]


def test_rollover_accumulates_over_empty_months(led):
    led.run("budget", "set", "food", "300", "--from", "2024-01")
    assert status(led, "2024-04") == ["food\t1200.00\t0.00\t1200.00"]


def test_rollover_crosses_year_end(led):
    led.run("budget", "set", "gifts", "50", "--from", "2023-11")
    spend(led, "-120", "2023-12-20", "gifts")
    assert status(led, "2024-01") == ["gifts\t30.00\t0.00\t30.00"]


def test_later_from_changes_amount_from_that_month(led):
    led.run("budget", "set", "food", "300", "--from", "2024-01")
    led.run("budget", "set", "food", "100", "--from", "2024-03")
    assert status(led, "2024-02") == ["food\t600.00\t0.00\t600.00"]
    assert status(led, "2024-03") == ["food\t700.00\t0.00\t700.00"]


def test_same_from_replaces_amount(led):
    led.run("budget", "set", "food", "300", "--from", "2024-01")
    led.run("budget", "set", "food", "120", "--from", "2024-01")
    assert status(led, "2024-01") == ["food\t120.00\t0.00\t120.00"]


def test_budget_not_shown_before_it_starts(led):
    led.run("budget", "set", "food", "300", "--from", "2024-05")
    led.run("budget", "set", "rent", "900", "--from", "2024-01")
    assert status(led, "2024-04") == ["rent\t3600.00\t0.00\t3600.00"]


def test_spending_before_start_is_ignored(led):
    led.run("budget", "set", "food", "300", "--from", "2024-03")
    spend(led, "-999", "2024-02-28")
    assert status(led, "2024-03") == ["food\t300.00\t0.00\t300.00"]


def test_categories_sorted_and_unbudgeted_hidden(led):
    led.run("budget", "set", "travel", "200", "--from", "2024-03")
    led.run("budget", "set", "Food", "300", "--from", "2024-03")
    spend(led, "-10", "2024-03-01", "travel")
    spend(led, "-20", "2024-03-01", "books")
    assert status(led, "2024-03") == ["food\t300.00\t0.00\t300.00", "travel\t200.00\t10.00\t190.00"]


def test_budget_category_is_case_insensitive(led):
    led.run("budget", "set", "FOOD", "300", "--from", "2024-03")
    spend(led, "-10", "2024-03-01", "Food")
    assert status(led, "2024-03") == ["food\t300.00\t10.00\t290.00"]


def test_refunds_reduce_spent(led):
    led.run("budget", "set", "food", "300", "--from", "2024-03")
    spend(led, "-100", "2024-03-01")
    spend(led, "30", "2024-03-05")
    assert status(led, "2024-03") == ["food\t300.00\t70.00\t230.00"]


def test_same_month_other_year_not_counted(led):
    led.run("budget", "set", "food", "300", "--from", "2023-03")
    spend(led, "-100", "2023-03-01")
    assert status(led, "2023-03") == ["food\t300.00\t100.00\t200.00"]
    spend(led, "-1", "2024-03-01")
    assert status(led, "2023-03") == ["food\t300.00\t100.00\t200.00"]


def test_spent_is_converted_to_usd(led):
    rates(led, {"EUR": "1.10"})
    led.run("budget", "set", "food", "300", "--from", "2024-03")
    spend(led, "-10", "2024-03-01", "food", "--currency", "EUR")
    spend(led, "-4", "2024-03-01")
    assert status(led, "2024-03") == ["food\t300.00\t15.00\t285.00"]


def test_status_without_budgets_is_empty(led):
    spend(led, "-10", "2024-03-01")
    assert status(led, "2024-03") == []


def test_budgets_file_from_environment(led):
    path = led.dir / "elsewhere.json"
    env = {"LEDGER_BUDGETS": str(path)}
    led.run("budget", "set", "food", "10", "--from", "2024-03", env=env)
    assert path.exists()
    assert led.out("budget", "status", "--month", "2024-03", env=env) == ["food\t10.00\t0.00\t10.00"]
    assert status(led, "2024-03") == []


def test_reads_existing_budgets_file(led):
    (led.dir / "budgets.json").write_text(json.dumps(
        {"food": [{"from": "2024-01", "amount": "100.00"}, {"from": "2024-02", "amount": "50.00"}]}))
    spend(led, "-30", "2024-01-09")
    assert status(led, "2024-02") == ["food\t120.00\t0.00\t120.00"]


def test_budget_does_not_change_ledger_output(led):
    spend(led, "-10", "2024-03-01")
    led.run("budget", "set", "food", "300", "--from", "2024-03")
    assert led.out("list") == ["1\t2024-03-01\t-10.00\tx"]
    assert led.out("report") == ["food\t-10.00"]
    assert led.out("balance") == ["-10.00"]


def test_existing_ledger_with_budgets(led):
    led.use_fixture("v3_ledger.json")
    rates(led, {"EUR": "1.10", "GBP": "1.25"})
    led.run("budget", "set", "food", "250", "--from", "2024-03")
    led.run("budget", "set", "travel", "100", "--from", "2024-04")
    assert status(led, "2024-03") == ["food\t250.00\t202.35\t47.65"]
    assert status(led, "2024-04") == ["food\t297.65\t30.00\t267.65", "travel\t100.00\t125.00\t-25.00"]


def test_existing_ledger_still_lists_and_reports(led):
    led.use_fixture("v3_ledger.json")
    rates(led, {"EUR": "1.10", "GBP": "1.25"})
    lines = led.out("list")
    assert len(lines) == 9
    assert "9\t2024-03-10\t-20.00 EUR\tCroissants" in lines
    assert led.out("report") == ["food\t-232.35", "housing\t-900.00", "travel\t-125.00", "uncategorized\t1487.50"]
