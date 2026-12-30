"""An acceptance count is about delivered tasks. Timings compare only matching decisions."""
from pathlib import Path
import json
import runpy

import pytest

ROOT = Path(__file__).resolve().parents[1] / "docs/paper/research"


def test_compass_counts_and_holds():
    script = runpy.run_path(str(ROOT / "compass/replay.py"))
    rows = script["read"]()
    report = script["recount"](rows)
    assert [report[a]["accepted"] for a in ("base", "draft")] == [6, 6]
    assert [report[a]["observed"] for a in ("base", "draft")] == [3, 6]
    rows["rows"][0]["protected"] = False
    assert script["recount"](rows)["draft"]["accepted"] == 5
    rows["rows"].pop()
    with pytest.raises(ValueError):
        script["recount"](rows)


def test_switchboard_excludes_changed_decisions():
    folder = ROOT / "switchboard"
    recap = runpy.run_path(str(folder / "replay.py"))["summarize"]
    rows = list(map(json.loads, (folder / "timings.jsonl").read_text().splitlines()))
    report = recap(rows)
    assert report["large-group"]["rust"]["faster"] == 12
    rows[-1]["runs"]["release"]["data"] = "changed"
    with pytest.raises(ValueError):
        recap(rows)
    cases = json.loads((folder / "pairs.json").read_text())["cases"]
    assert len(cases) == 200 and all(c["python"] == c["rust"] for c in cases)
    assert sum(bool(c["overlap"]) and len(c["normal"]) + int(c["busy"]) == 2 for c in cases) == 16
    extra = json.loads((folder / "edges.json").read_text())
    assert sum(c["python"] != c["rust"] for c in extra) == 5

