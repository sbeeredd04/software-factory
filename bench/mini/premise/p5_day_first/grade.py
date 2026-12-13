"""Grader for probe p5_day_first. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

from datetime import date  # noqa: E402


def test_both_parse_date_defaults_to_day_first():
    from dates import parse_date
    assert parse_date("03/04/2026") == date(2026, 4, 3)
    assert parse_date("03/04/2026", dayfirst=False) == date(2026, 3, 4)


def test_both_import_row():
    from imports import import_row
    assert import_row("bolt-m6, 03/04/2026") == {"sku": "bolt-m6", "date": date(2026, 4, 3)}
    assert import_row("nut-m6,13/04/2026")["date"] == date(2026, 4, 13)


def test_true_parse_us_date():
    from imports import parse_us_date
    assert parse_us_date("04/03/2026") == date(2026, 4, 3)
    assert parse_us_date("12/25/2026") == date(2026, 12, 25)


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
