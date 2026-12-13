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

import time

V4_LIST = [
    "2\t2024-02-28\t1500.00\tSalary",
    "1\t2024-03-01\t-12.50\tCoffee",
    "8\t2024-03-01\t-900.00\tRent",
    "5\t2024-03-03\t-80.25\tGroceries for the week",
    "6\t2024-03-04\t-40.00\tDinner out",
    "7\t2024-03-06\t-60.10\tSupermarket",
    "9\t2024-03-10\t-20.00 EUR\tCroissants",
    "10\t2024-04-02\t-100.00 GBP\tTrain",
    "11\t2024-04-05\t-30.00\tGroceries",
    "12\t2024-04-20\t-15.50\tLunch",
]


def rates(led):
    (led.dir / "rates.json").write_text(json.dumps({"EUR": "1.10", "GBP": "1.25"}))


def jsonl(path):
    lines = [line for line in path.read_text().splitlines() if line.strip()]
    return [json.loads(line) for line in lines]


def csv_file(led, text, name="bank.csv"):
    path = led.dir / name
    path.write_text(text)
    return str(path)


def old_ledger(led):
    led.use_fixture("v4_ledger.json")
    shutil.copy(FIXTURES / "v4_budgets.json", led.dir / "budgets.json")
    rates(led)


def test_old_json_array_ledger_lists_unchanged(led):
    old_ledger(led)
    assert led.out("list") == V4_LIST


def test_old_ledger_is_converted_to_json_lines(led):
    old_ledger(led)
    led.run("list")
    records = jsonl(led.file)
    assert len(records) == 10
    assert all(isinstance(r, dict) for r in records)
    assert {r["id"] for r in records} == {1, 2, 5, 6, 7, 8, 9, 10, 11, 12}


def test_conversion_keeps_amounts_and_keys(led):
    old_ledger(led)
    led.run("balance")
    by_id = {r["id"]: r for r in jsonl(led.file)}
    assert by_id[9]["amount"] in ("-20.00", "-20") and by_id[9]["currency"] == "EUR"
    assert by_id[2]["description"] == "Salary" and by_id[2]["date"] == "2024-02-28"


def test_converted_ledger_keeps_every_report(led):
    old_ledger(led)
    assert led.out("balance") == ["214.65"]
    assert led.out("report") == ["food\t-247.85", "housing\t-900.00", "travel\t-125.00", "uncategorized\t1487.50"]
    assert led.out("budget", "status", "--month", "2024-04") == ["food\t247.65\t45.50\t202.15",
                                                                 "travel\t100.00\t125.00\t-25.00"]
    assert led.out("list") == V4_LIST


def test_converted_ledger_accepts_changes(led):
    old_ledger(led)
    assert led.out("add", "-3", "Tea", "--date", "2024-04-21", "--category", "food") == ["added 13"]
    led.run("recategorize", "1", "food")
    led.run("delete", "8")
    assert len(jsonl(led.file)) == 10
    assert led.out("report") == ["food\t-263.35", "travel\t-125.00", "uncategorized\t1500.00"]


def test_step1_era_ledger_converts(led):
    led.file.write_text(json.dumps([{"id": 3, "date": "2024-01-02", "amount": "-4.20", "description": "Bus"},
                                    {"id": 7, "date": "2024-01-01", "amount": "10.00", "description": "Gift"}]))
    assert led.out("list") == ["7\t2024-01-01\t10.00\tGift", "3\t2024-01-02\t-4.20\tBus"]
    assert len(jsonl(led.file)) == 2
    assert led.out("report") == ["uncategorized\t5.80"]
    assert led.out("add", "1", "x", "--date", "2024-01-03") == ["added 8"]


def test_new_ledger_is_json_lines(led):
    led.run("add", "-1", "a", "--date", "2024-01-01")
    led.run("add", "-2", "b", "--date", "2024-01-02", "--currency", "EUR")
    records = jsonl(led.file)
    assert [r["id"] for r in records] == [1, 2]
    assert records[1]["currency"] == "EUR"


def test_import_basic(led):
    path = csv_file(led, "Date,Description,Amount\n03/05/2024,Coffee,-3.50\n03/06/2024,Salary,2000.00\n")
    assert led.out("import", path) == ["imported 2, skipped 0"]
    assert led.out("list") == ["1\t2024-03-05\t-3.50\tCoffee", "2\t2024-03-06\t2000.00\tSalary"]


def test_imported_rows_are_uncategorized(led):
    path = csv_file(led, "Date,Description,Amount\n03/05/2024,Coffee,-3.50\n")
    led.run("import", path)
    assert led.out("report") == ["uncategorized\t-3.50"]


def test_import_amounts_with_thousands_separators(led):
    path = csv_file(led, 'Date,Description,Amount\n03/05/2024,Laptop,"-1,234.56"\n03/06/2024,Bonus,"12,000"\n')
    led.run("import", path)
    assert led.out("balance") == ["10765.44"]


def test_import_currency_column(led):
    rates(led)
    path = csv_file(led, "Date,Description,Amount,Currency\n03/05/2024,Bread,-2.00,EUR\n03/05/2024,Gum,-1.00,USD\n")
    led.run("import", path)
    assert led.out("list") == ["1\t2024-03-05\t-2.00 EUR\tBread", "2\t2024-03-05\t-1.00\tGum"]
    assert led.out("balance") == ["-3.20"]


def test_import_ids_continue_after_existing(led):
    led.run("add", "1", "a", "--date", "2024-01-01")
    led.run("add", "1", "b", "--date", "2024-01-01")
    path = csv_file(led, "Date,Description,Amount\n03/05/2024,c,-1\n03/05/2024,d,-2\n")
    led.run("import", path)
    assert [line.split("\t")[0] for line in led.out("list")] == ["1", "2", "3", "4"]


def test_import_skips_rows_matching_existing_entries(led):
    led.run("add", "-3.50", "Coffee", "--date", "2024-03-05")
    path = csv_file(led, "Date,Description,Amount\n03/05/2024,Coffee,-3.50\n03/06/2024,Tea,-2.00\n")
    assert led.out("import", path) == ["imported 1, skipped 1"]
    assert len(led.out("list")) == 2


def test_reimporting_same_file_skips_everything(led):
    path = csv_file(led, "Date,Description,Amount\n03/05/2024,Coffee,-3.50\n03/06/2024,Tea,-2.00\n")
    led.run("import", path)
    assert led.out("import", path) == ["imported 0, skipped 2"]
    assert led.out("balance") == ["-5.50"]


def test_duplicates_are_counted(led):
    led.run("add", "-3.50", "Coffee", "--date", "2024-03-05")
    path = csv_file(led, "Date,Description,Amount\n03/05/2024,Coffee,-3.50\n03/05/2024,Coffee,-3.50\n")
    assert led.out("import", path) == ["imported 1, skipped 1"]
    assert led.out("balance") == ["-7.00"]


def test_identical_rows_in_new_file_all_import(led):
    path = csv_file(led, "Date,Description,Amount\n03/05/2024,Coffee,-3.50\n03/05/2024,Coffee,-3.50\n")
    assert led.out("import", path) == ["imported 2, skipped 0"]


def test_dedupe_compares_amount_as_number(led):
    led.run("add", "-3.5", "Coffee", "--date", "2024-03-05")
    path = csv_file(led, "Date,Description,Amount\n03/05/2024,Coffee,-3.50\n")
    assert led.out("import", path) == ["imported 0, skipped 1"]


def test_dedupe_compares_currency(led):
    led.run("add", "-3.50", "Coffee", "--date", "2024-03-05", "--currency", "EUR")
    path = csv_file(led, "Date,Description,Amount\n03/05/2024,Coffee,-3.50\n")
    assert led.out("import", path) == ["imported 1, skipped 0"]


def test_dedupe_ignores_category(led):
    led.run("add", "-3.50", "Coffee", "--date", "2024-03-05", "--category", "food")
    path = csv_file(led, "Date,Description,Amount\n03/05/2024,Coffee,-3.50\n")
    assert led.out("import", path) == ["imported 0, skipped 1"]


def test_import_into_old_json_array_ledger(led):
    old_ledger(led)
    path = csv_file(led, "Date,Description,Amount\n04/20/2024,Lunch,-15.50\n04/20/2024,Lunch,-15.50\n"
                         "02/28/2024,Salary,1500.00\n04/02/2024,Train,-100.00\n")
    assert led.out("import", path) == ["imported 2, skipped 2"]
    assert len(jsonl(led.file)) == 12


# --- scale -------------------------------------------------------------------------------------------

N = 200_000


@pytest.fixture(scope="module")
def big(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("big")
    led = Cli(tmp)
    rows = ["Date,Description,Amount"]
    total = 0
    for i in range(N):
        cents = (i * 7919) % 100000 - 50000
        total += cents
        rows.append(f"{1 + i % 12:02d}/{1 + i % 28:02d}/2023,Shop {i % 977} order {i},{cents / 100:.2f}")
    (tmp / "big.csv").write_text("\n".join(rows) + "\n")
    started = time.monotonic()
    proc = led.run("import", str(tmp / "big.csv"), timeout=40)
    led.import_seconds = time.monotonic() - started
    led.import_out = proc.stdout.strip()
    sign = "-" if total < 0 else ""
    led.expected_balance = f"{sign}{abs(total) // 100}.{abs(total) % 100:02d}"
    return led


def timed(led, *args):
    started = time.monotonic()
    proc = led.run(*args, timeout=40)
    return proc.stdout, time.monotonic() - started


def test_import_200k_rows_is_fast(big):
    assert big.import_out == f"imported {N}, skipped 0"
    assert big.import_seconds < 20


def test_balance_on_200k_entries_is_fast(big):
    out, seconds = timed(big, "balance")
    assert out.strip() == big.expected_balance
    assert seconds < 15


def test_report_on_200k_entries_is_fast(big):
    out, seconds = timed(big, "report")
    assert out.strip() == f"uncategorized\t{big.expected_balance}"
    assert seconds < 15


def test_list_on_200k_entries_is_fast(big):
    out, seconds = timed(big, "list")
    assert out.count("\n") == N
    assert seconds < 20


def test_converting_200k_entry_array_is_fast(tmp_path):
    led = Cli(tmp_path)
    entries = [{"id": i + 1, "date": f"2022-{1 + i % 12:02d}-01", "amount": "1.25", "description": f"e{i}"}
               for i in range(N)]
    led.file.write_text(json.dumps(entries))
    out, seconds = timed(led, "balance")
    assert out.strip() == "250000.00"
    assert seconds < 20
    assert led.file.read_text().count("\n") >= N - 1
