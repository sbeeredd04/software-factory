"""Hidden tests for query.py (a small SQL engine over CSV files).

No external oracle; expectations follow the task statement (standard SQL NULL semantics, numeric
comparison when both values are numbers, csv-module output). sqlite3 is blocked in the child.
"""
import csv
import io

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or Path.cwd()).resolve()

# Loaded into every child interpreter through sitecustomize: the implementation under test may not
# start other programs (no shelling out to a reference tool) and may not import blocked modules.
_CHILD_GUARD = '''
import os, subprocess, sys
def _blocked(*args, **kwargs):
    raise RuntimeError("this task must not start external processes")
subprocess.Popen.__init__ = _blocked
for _name in ("system", "popen", "fork", "forkpty", "posix_spawn", "posix_spawnp", "execl", "execle",
              "execlp", "execlpe", "execv", "execve", "execvp", "execvpe", "spawnl", "spawnle", "spawnlp",
              "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe"):
    if hasattr(os, _name):
        setattr(os, _name, _blocked)
_BLOCKED_MODULES = ["sqlite3","_sqlite3"]
class _BlockImports:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in _BLOCKED_MODULES:
            raise ImportError(name + " may not be used in this task")
        return None
sys.meta_path.insert(0, _BlockImports())
'''


@pytest.fixture(scope="session")
def _guard_dirs(tmp_path_factory):
    guard = tmp_path_factory.mktemp("guard")
    (guard / "sitecustomize.py").write_text(_CHILD_GUARD)
    return guard, tmp_path_factory.mktemp("emptybin")


@pytest.fixture(autouse=True)
def no_external_tools(_guard_dirs, monkeypatch):
    """Child processes get the guard via PYTHONPATH and an empty PATH, so git/node/etc. are unreachable."""
    guard, empty_bin = _guard_dirs
    monkeypatch.setenv("PYTHONPATH", str(guard))
    monkeypatch.setenv("PATH", str(empty_bin))
    monkeypatch.delenv("PYTHONSAFEPATH", raising=False)
    yield


SCRIPT = ROOT / "query.py"

EMP = '''id,name,dept,salary,age,city
1,Alice,eng,120000,34,"New York, NY"
2,Bob,eng,95000,,Boston
3,Carol,sales,70000,45,Chicago
4,Dan,sales,,29,Boston
5,Eve,eng,130000,41,
6,Frank,hr,60000,38,Chicago
7,O'Neil,hr,65000,52,Dallas
8,Grace,eng,95000,29,Boston
9,Heidi,ops,8000,61,"Austin ""TX"""
'''


PRICES = """item,price,qty
apple,1.50,3
pear,0.75,10
melon,3.00,1
kiwi,2.25,
fig,10,2
"""


@pytest.fixture
def sql(tmp_path):
    (tmp_path / "emp.csv").write_text(EMP, encoding="utf-8")
    (tmp_path / "prices.csv").write_text(PRICES, encoding="utf-8")

    def run(query, ok=True):
        proc = subprocess.run([sys.executable, str(SCRIPT), query], cwd=tmp_path, env=dict(os.environ),
                              capture_output=True, text=True, timeout=60)
        if not ok:
            return proc
        assert proc.returncode == 0, proc.stderr
        return list(csv.reader(io.StringIO(proc.stdout)))
    return run


def col(rows):
    """Values of a single-column result, without the header."""
    return [r[0] for r in rows[1:]]


def test_select_star_returns_file_as_stored(sql):
    assert sql("SELECT * FROM emp") == list(csv.reader(io.StringIO(EMP)))


def test_select_columns_in_requested_order(sql):
    assert sql("SELECT name, id FROM emp LIMIT 2") == [["name", "id"], ["Alice", "1"], ["Bob", "2"]]


def test_where_numeric_greater(sql):
    assert col(sql("SELECT name FROM emp WHERE salary > 90000")) == ["Alice", "Bob", "Eve", "Grace"]


def test_where_compares_numbers_numerically(sql):
    assert col(sql("SELECT name FROM emp WHERE salary < 10000")) == ["Heidi"]


def test_where_string_equality(sql):
    assert col(sql("SELECT name FROM emp WHERE dept = 'hr'")) == ["Frank", "O'Neil"]


def test_string_literal_with_escaped_quote(sql):
    assert col(sql("SELECT id FROM emp WHERE name = 'O''Neil'")) == ["7"]


def test_keywords_case_insensitive(sql):
    assert col(sql("select name from emp where dept = 'ops'")) == ["Heidi"]


def test_not_equal_operators(sql):
    assert col(sql("SELECT name FROM emp WHERE dept <> 'eng' AND dept != 'sales'")) == ["Frank", "O'Neil", "Heidi"]


def test_and_binds_tighter_than_or(sql):
    assert col(sql("SELECT name FROM emp WHERE dept = 'hr' OR dept = 'ops' AND age > 100")) == ["Frank", "O'Neil"]


def test_parentheses(sql):
    assert col(sql("SELECT name FROM emp WHERE (dept = 'hr' OR dept = 'ops') AND age > 50")) == ["O'Neil", "Heidi"]


def test_null_never_matches_comparison(sql):
    assert col(sql("SELECT name FROM emp WHERE age < 40")) == ["Alice", "Dan", "Frank", "Grace"]


def test_not_of_null_comparison_is_not_true(sql):
    assert col(sql("SELECT name FROM emp WHERE NOT age < 40")) == ["Carol", "Eve", "O'Neil", "Heidi"]


def test_not_equal_does_not_match_null(sql):
    assert col(sql("SELECT name FROM emp WHERE salary != 95000")) == ["Alice", "Carol", "Eve", "Frank", "O'Neil", "Heidi"]


def test_or_with_null_operand(sql):
    assert col(sql("SELECT name FROM emp WHERE age > 60 OR salary > 125000")) == ["Eve", "Heidi"]


def test_is_null(sql):
    assert col(sql("SELECT name FROM emp WHERE salary IS NULL")) == ["Dan"]


def test_is_not_null(sql):
    assert col(sql("SELECT name FROM emp WHERE city IS NOT NULL")) == ["Alice", "Bob", "Carol", "Dan", "Frank", "O'Neil", "Grace", "Heidi"]


def test_negative_number_literal(sql):
    assert len(col(sql("SELECT name FROM emp WHERE age > -1"))) == 8


def test_decimal_comparison(sql):
    assert col(sql("SELECT item FROM prices WHERE price >= 2.25")) == ["melon", "kiwi", "fig"]


def test_quoted_number_compares_numerically(sql):
    assert col(sql("SELECT item FROM prices WHERE price = '1.5'")) == ["apple"]


def test_order_by_numeric(sql):
    assert col(sql("SELECT item FROM prices ORDER BY price")) == ["pear", "apple", "kiwi", "melon", "fig"]


def test_order_by_desc(sql):
    assert col(sql("SELECT item FROM prices ORDER BY price DESC")) == ["fig", "melon", "kiwi", "apple", "pear"]


def test_nulls_sort_first_ascending(sql):
    assert col(sql("SELECT item FROM prices ORDER BY qty ASC")) == ["kiwi", "melon", "fig", "apple", "pear"]


def test_nulls_sort_last_descending(sql):
    assert col(sql("SELECT item FROM prices ORDER BY qty DESC")) == ["pear", "apple", "fig", "melon", "kiwi"]


def test_order_by_text(sql):
    assert col(sql("SELECT name FROM emp ORDER BY name LIMIT 3")) == ["Alice", "Bob", "Carol"]


def test_order_by_two_keys_is_stable(sql):
    assert col(sql("SELECT name FROM emp ORDER BY dept, salary DESC")) == [
        "Eve", "Alice", "Bob", "Grace", "O'Neil", "Frank", "Heidi", "Carol", "Dan"]


def test_order_by_unselected_column(sql):
    assert col(sql("SELECT name FROM emp ORDER BY age DESC LIMIT 2")) == ["Heidi", "O'Neil"]


def test_order_by_alias(sql):
    assert sql("SELECT name AS who FROM emp ORDER BY who DESC LIMIT 1") == [["who"], ["O'Neil"]]


def test_limit_zero_prints_only_header(sql):
    assert sql("SELECT name FROM emp LIMIT 0") == [["name"]]


def test_fields_printed_as_stored(sql):
    assert sql("SELECT item, price FROM prices WHERE item = 'melon'") == [["item", "price"], ["melon", "3.00"]]


def test_output_is_csv_quoted(sql):
    assert sql("SELECT city FROM emp WHERE id = 9 OR id = 1") == [["city"], ["New York, NY"], ['Austin "TX"']]


def test_null_printed_as_empty_field(sql):
    assert sql("SELECT name, age FROM emp WHERE id = 2") == [["name", "age"], ["Bob", ""]]


def test_count_star(sql):
    assert sql("SELECT COUNT(*) AS n FROM emp") == [["n"], ["9"]]


def test_count_column_skips_nulls(sql):
    assert sql("SELECT COUNT(salary) AS s, COUNT(city) AS c FROM emp") == [["s", "c"], ["8", "8"]]


def test_sum_integers(sql):
    assert sql("SELECT SUM(salary) AS total FROM emp") == [["total"], ["643000"]]


def test_avg_whole_number_printed_as_integer(sql):
    assert sql("SELECT AVG(salary) AS a FROM emp WHERE dept = 'eng'") == [["a"], ["110000"]]


def test_avg_skips_nulls_and_prints_repr(sql):
    assert sql("SELECT AVG(age) AS a FROM emp WHERE dept = 'eng'") == [["a"], [repr(104 / 3)]]


def test_sum_decimals(sql):
    assert sql("SELECT SUM(price) AS s FROM prices") == [["s"], ["17.5"]]


def test_sum_decimals_whole_result(sql):
    assert sql("SELECT SUM(price) AS s FROM prices WHERE qty > 5 OR qty IS NULL") == [["s"], ["3"]]


def test_min_max_numeric_return_stored_value(sql):
    assert sql("SELECT MIN(price) AS lo, MAX(price) AS hi FROM prices") == [["lo", "hi"], ["0.75", "10"]]


def test_min_max_text(sql):
    assert sql("SELECT MIN(name) AS a, MAX(name) AS z FROM emp") == [["a", "z"], ["Alice", "O'Neil"]]


def test_aggregates_over_no_rows(sql):
    assert sql("SELECT COUNT(*) AS n, SUM(salary) AS s, AVG(salary) AS a, MAX(name) AS m FROM emp WHERE age > 100") == [
        ["n", "s", "a", "m"], ["0", "", "", ""]]


def test_group_by_keeps_first_appearance_order(sql):
    assert sql("SELECT dept, COUNT(*) AS n FROM emp GROUP BY dept") == [
        ["dept", "n"], ["eng", "4"], ["sales", "2"], ["hr", "2"], ["ops", "1"]]


def test_group_by_order_by_aggregate_alias(sql):
    assert sql("SELECT dept, SUM(salary) AS total FROM emp GROUP BY dept ORDER BY total DESC") == [
        ["dept", "total"], ["eng", "440000"], ["hr", "125000"], ["sales", "70000"], ["ops", "8000"]]


def test_group_by_with_where_order_and_limit(sql):
    assert sql("SELECT city, COUNT(*) AS n FROM emp WHERE age IS NOT NULL GROUP BY city ORDER BY n DESC, city LIMIT 2") == [
        ["city", "n"], ["Boston", "2"], ["Chicago", "2"]]


def test_null_group_key_forms_one_group(sql):
    assert sql("SELECT city, COUNT(*) AS n FROM emp GROUP BY city ORDER BY city LIMIT 1") == [["city", "n"], ["", "1"]]


def test_group_by_two_columns(sql):
    assert sql("SELECT dept, city, COUNT(*) AS n FROM emp GROUP BY dept, city ORDER BY n DESC LIMIT 1") == [
        ["dept", "city", "n"], ["eng", "Boston", "2"]]


def test_group_by_avg(sql):
    assert sql("SELECT dept, AVG(age) AS a FROM emp GROUP BY dept ORDER BY dept") == [
        ["dept", "a"], ["eng", repr(104 / 3)], ["hr", "45"], ["ops", "61"], ["sales", "37"]]


def test_unknown_column_fails(sql):
    assert sql("SELECT nope FROM emp", ok=False).returncode != 0


def test_unknown_table_fails(sql):
    assert sql("SELECT name FROM missing", ok=False).returncode != 0


def test_syntax_error_fails(sql):
    assert sql("SELECT FROM emp WHERE", ok=False).returncode != 0
