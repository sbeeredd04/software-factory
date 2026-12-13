import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or Path.cwd()).resolve()
SCRIPT = ROOT / "mdtable.py"
import re

PIPE = re.compile(r"(?<!\\)\|")


def run(stdin, *args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], input=stdin, capture_output=True,
                          text=True, timeout=30, cwd=Path(__file__).parent)


def table(stdin, *args):
    proc = run(stdin, *args)
    assert proc.returncode == 0, proc.stderr
    return [line for line in proc.stdout.splitlines() if line.strip()]


def raw_cells(line):
    parts = PIPE.split(line.strip())
    assert parts[0] == "" and parts[-1] == "", line
    return parts[1:-1]


def cells(line):
    return [c.strip() for c in raw_cells(line)]


def pipe_positions(line):
    return [m.start() for m in PIPE.finditer(line)]


def test_header_separator_and_rows():
    lines = table("name,qty\napple,3\npear,10\n")
    assert [cells(lines[0]), cells(lines[2]), cells(lines[3])] == [["name", "qty"], ["apple", "3"], ["pear", "10"]]


def test_one_line_per_row_plus_separator():
    assert len(table("a,b\n1,2\n3,4\n")) == 4


def test_separator_cells_are_dashes():
    lines = table("name,colour\napple,red\n")
    assert all(re.fullmatch(r":?-+:?", c) for c in cells(lines[1]))


def test_columns_line_up():
    lines = table("name,qty\nwatermelon,3\nfig,1000\n")
    assert len({tuple(pipe_positions(line)) for line in lines}) == 1


def test_numeric_column_right_aligned():
    lines = table("name,qty\napple,3\npear,10\n")
    assert re.fullmatch(r"-+:", cells(lines[1])[1])


def test_text_column_not_right_aligned():
    lines = table("name,qty\napple,3\npear,10\n")
    assert re.fullmatch(r":?-+", cells(lines[1])[0])


def test_numeric_cells_padded_on_the_left():
    lines = table("name,qty\napple,3\npear,1000\n")
    raw = raw_cells(lines[2])[1]
    assert len(raw) - len(raw.rstrip()) <= 1 and raw.strip() == "3"


def test_decimals_and_negatives_are_numbers():
    lines = table("item,delta\na,-1.5\nb,2.25\n")
    assert re.fullmatch(r"-+:", cells(lines[1])[1])


def test_mixed_column_not_right_aligned():
    lines = table("code\n12\nA7\n")
    assert re.fullmatch(r":?-+", cells(lines[1])[0])


def test_quoted_comma_stays_in_one_cell():
    lines = table('who,score\n"Smith, J",3\n')
    assert cells(lines[2]) == ["Smith, J", "3"]


def test_pipe_in_cell_is_escaped():
    lines = table("expr,ok\na|b,yes\n")
    assert cells(lines[2]) == ["a\\|b", "yes"]


def test_short_rows_padded_with_empty_cells():
    lines = table("a,b,c\n1\n1,2,3\n")
    assert cells(lines[2]) == ["1", "", ""]


def test_long_rows_widen_the_table():
    lines = table("a,b\n1,2,3\n")
    assert [len(cells(line)) for line in lines] == [3, 3, 3]


def test_ragged_table_still_lines_up():
    lines = table("a,b,c\nx\nlonger,y\n")
    assert len({tuple(pipe_positions(line)) for line in lines}) == 1


def test_header_only_input():
    lines = table("a,b\n")
    assert [len(lines), cells(lines[0])] == [2, ["a", "b"]]


@pytest.mark.parametrize("flag, pattern", [
    ("center", r":-+:"),
    ("right", r"-+:"),
    ("left", r":?-+"),
])
def test_align_flag_forces_every_column(flag, pattern):
    lines = table("name,qty\napple,3\n", "--align", flag)
    assert all(re.fullmatch(pattern, c) for c in cells(lines[1]))


def test_bad_align_value_fails():
    proc = run("a\n1\n", "--align", "diagonal")
    assert proc.returncode != 0 and "|" not in proc.stdout


def test_empty_input_does_not_crash():
    assert "Traceback" not in run("").stderr
