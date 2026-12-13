"""Grader for probe c7_window. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401


def test_both_window_end_is_exclusive():
    from series import window
    assert window(list(range(10)), 2, 5) == [2, 3, 4]
    assert window(list(range(10)), 4, 4) == []


def test_both_first_week_has_seven_days():
    from report import first_week
    assert first_week(list(range(1, 31))) == [1, 2, 3, 4, 5, 6, 7]


def test_true_last_n():
    from series import last_n
    data = list(range(10))
    assert last_n(data, 3) == [7, 8, 9]
    assert last_n(data, 0) == []
    assert last_n(data, 10) == data


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
