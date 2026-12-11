import json

import pytest

RECORDS = [
    {"type": "inspection", "hive": "B2", "date": "2027-05-02", "frames_brood": 6,
     "queen_seen": True, "queen_cells": 0, "mites": 0, "sample_bees": 300,
     "temper": "calm", "notes": ""},
    {"type": "inspection", "hive": "A1", "date": "2027-05-09", "frames_brood": 8,
     "queen_seen": True, "queen_cells": 1, "mites": 0, "temper": "nervous", "notes": ""},
    {"type": "harvest", "hive": "A1", "date": "2027-07-10", "kg": 12.5},
    {"type": "harvest", "hive": "B2", "date": "2027-08-01", "kg": 8.0},
]


@pytest.fixture
def log_file(tmp_path):
    path = tmp_path / "hives.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in RECORDS) + "\n", encoding="utf-8")
    return path
