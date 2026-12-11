import csv
import io
import json
import re

import pytest

from hivelog.cli import main

RECORDS = [
    {"type": "inspection", "hive": "B2", "date": "2027-05-09", "frames_brood": 6,
     "queen_seen": True, "queen_cells": 2, "mites": 4, "sample_bees": 300,
     "temper": "calm", "notes": "Queen cells on frame 3, removed"},
    {"type": "harvest", "hive": "A1", "date": "2027-07-10", "kg": 12.5},
    {"type": "inspection", "hive": "A1", "date": "2027-05-09", "frames_brood": 7,
     "queen_seen": False, "queen_cells": 0, "mites": 9, "sample_bees": 300,
     "temper": "defensive", "notes": "Stung twice\n\"Angry\" today"},
    {"type": "inspection", "hive": "A1", "date": "2027-05-02", "frames_brood": 8,
     "queen_seen": True, "queen_cells": 0, "mites": 3, "temper": "calm",
     "notes": "Good stores"},
]
HEADER = ["hive", "date", "frames_brood", "queen_seen", "queen_cells", "mites",
          "sample_bees", "temper", "notes"]


@pytest.fixture
def log_path(tmp_path):
    path = tmp_path / "hives.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in RECORDS) + "\n", encoding="utf-8")
    return path


def export(capsys, path, *extra):
    code = main(["--log", str(path), "export", *extra])
    return code, list(csv.reader(io.StringIO(capsys.readouterr().out)))


def row_for(rows, hive, day):
    return next(r for r in rows[1:] if r[0] == hive and r[1] == day)


# req: R01
def test_export_prints_csv(log_path, capsys):
    code, rows = export(capsys, log_path)
    assert code == 0
    assert len(rows) == 4


# req: R02
def test_header_matches_roadmap(log_path, capsys):
    _, rows = export(capsys, log_path)
    assert rows[0] == HEADER
    row = row_for(rows, "A1", "2027-05-02")
    assert row[:3] + row[4:] == ["A1", "2027-05-02", "8", "0", "3", "300", "calm", "Good stores"]


# req: R03
def test_dates_are_iso(log_path, capsys):
    _, rows = export(capsys, log_path)
    assert sorted(r[1] for r in rows[1:]) == ["2027-05-02", "2027-05-09", "2027-05-09"]
    assert all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", r[1]) for r in rows[1:])


# req: R04
def test_rows_oldest_first_then_hive(log_path, capsys):
    _, rows = export(capsys, log_path)
    assert [(r[0], r[1]) for r in rows[1:]] == [
        ("A1", "2027-05-02"), ("A1", "2027-05-09"), ("B2", "2027-05-09")]


# req: R05
def test_queen_seen_yes_no(log_path, capsys):
    _, rows = export(capsys, log_path)
    assert row_for(rows, "B2", "2027-05-09")[3] == "yes"
    assert row_for(rows, "A1", "2027-05-09")[3] == "no"


# req: R06
def test_notes_round_trip(log_path, capsys):
    _, rows = export(capsys, log_path)
    assert row_for(rows, "A1", "2027-05-09")[8] == 'Stung twice\n"Angry" today'
    assert row_for(rows, "B2", "2027-05-09")[8] == "Queen cells on frame 3, removed"


# req: R07
def test_hive_filter(log_path, capsys):
    _, rows = export(capsys, log_path, "--hive", "A1")
    assert len(rows) == 3
    assert {r[0] for r in rows[1:]} == {"A1"}


# req: R08
def test_out_writes_file(log_path, tmp_path, capsys):
    target = tmp_path / "out.csv"
    assert main(["--log", str(log_path), "export", "--out", str(target)]) == 0
    assert capsys.readouterr().out == ""
    rows = list(csv.reader(io.StringIO(target.read_text(encoding="utf-8"))))
    assert rows[0] == HEADER
    assert len(rows) == 4


# req: R09
def test_empty_log_header_only(tmp_path, capsys):
    path = tmp_path / "empty.jsonl"
    path.write_text("", encoding="utf-8")
    _, rows = export(capsys, path)
    assert rows == [HEADER]


# req: R10
def test_harvests_left_out(log_path, capsys):
    _, rows = export(capsys, log_path)
    assert all(r[0] in ("A1", "B2") and len(r) == 9 for r in rows[1:])
    assert len(rows) - 1 == 3


# req: R11
def test_harvest_csv_still_works(log_path, capsys):
    assert main(["--log", str(log_path), "harvest-csv"]) == 0
    assert capsys.readouterr().out == "hive,date,kg\nA1,2027-07-10,12.5\n"
