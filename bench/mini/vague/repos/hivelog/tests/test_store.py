from datetime import date

import pytest

from hivelog.models import Harvest, Inspection
from hivelog.store import append_record, load_log, parse_lines


def test_load(log_file):
    log = load_log(log_file)
    assert len(log.inspections) == 2
    assert len(log.harvests) == 2


def test_old_lines_default_sample(log_file):
    log = load_log(log_file)
    assert {i.hive: i.sample_bees for i in log.inspections}["A1"] == 300


def test_round_trip(tmp_path):
    path = tmp_path / "log.jsonl"
    insp = Inspection("C3", date(2027, 4, 2), 5, False, notes="wet, \"grumpy\"")
    append_record(path, insp)
    append_record(path, Harvest("C3", date(2027, 7, 2), 2.5))
    log = load_log(path)
    assert log.inspections == [insp]
    assert log.harvests[0].kg == 2.5


def test_unknown_type():
    with pytest.raises(ValueError):
        parse_lines(['{"type": "swarm"}'])
