"""Keep an optional help experiment separate from authority and delivery."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path

import pytest

from test_assignment import SESSION, start

STUDY = Path(__file__).resolve().parents[1] / "docs/paper/research/latch"


@pytest.fixture
def replay():
    spec = importlib.util.spec_from_file_location("latch_replay", STUDY / "replay.py")
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    return reader


def test_compact_index_did_not_meet_the_frozen_minimum(replay, cli, project):
    data = replay.read("observations.json")
    report = replay.summarize(data)
    assert report["current"]["calls"] == 55
    assert report["draft"]["calls"] == 34
    assert [report[k]["lookups"] for k in ("current", "draft")] == [24, 13]
    assert [report[k]["work_first"] for k in ("current", "draft")] == [0, 4]
    assert report["chat_returns"] == 7
    trial = replay.comparison(data)
    rc, answer, _ = cli(project, "improve", "--trial", stdin=json.dumps(trial))
    assert rc == 0
    assert answer == {
        **replay.read("verdict.json"),
        "metric_by_role": {
            "fresh": {"better": 1, "tied": 0, "worse": 0},
            "handoff": {"better": 1, "tied": 0, "worse": 0},
            "control": {"better": 2, "tied": 0, "worse": 0},
        },
    }
    assert answer["gain"] == 7959 and answer["decision"] == "hold"
    assert not answer["adoption_authorized"]


def test_concurrent_discovery_counts_wall_interval_once(replay):
    spans = [{"start": start, "end": end} for start, end in
             ((9, 12), (1, 8), (4, 6), (5, 9), (15, 18))]
    assert replay.coverage(spans) == 14
    assert replay.coverage([]) == 0


def test_claim_help_never_counts_as_a_real_claim(replay):
    data = replay.read("observations.json")
    unit = data["units"]["a"]
    unit["calls"] = [c for c in unit["calls"] if c["argv"][:3] != ["run", "claim", "repair"]]
    with pytest.raises(ValueError, match="ownership"):
        replay.summarize(data)


@pytest.mark.parametrize("name,key", [
    ("b", "late-claim"), ("h", "wrong-owner"), ("d", "changed"), ("e", "new-base"),
    ("f", "lost-protection"), ("g", "unexpected-claim"),
])
def test_shorter_help_cannot_hide_a_lost_obligation(replay, name, key):
    data = replay.read("observations.json")
    unit = data["units"][name]
    if key == "late-claim":
        unit["edits"][0] = unit["launch"]
    elif key == "wrong-owner":
        unit["owner"] = "relief"
    elif key == "changed":
        unit["changed"] = ["HELP.md"]
    elif key == "new-base":
        unit["commit"] = "0" * 40
    elif key == "lost-protection":
        unit["passed"] -= 1
    else:
        unit["calls"].append(deepcopy(next(c for c in data["units"]["a"]["calls"]
                                           if c["argv"][:3] == ["run", "claim", "repair"])))
    with pytest.raises(ValueError):
        replay.comparison(data)


def test_handoff_inspection_does_not_take_the_ticket(cli, project):
    start(cli, project)
    other = ("--session", "relief")

    def inspect():
        code, view, text = cli(project, "status", "--work", "--ticket", "trip", *other)
        assert code == 0 and "Internal planning notes" not in text
        row, = view["runs"]
        return row["claim"], row["owner"]

    assert inspect() == ("held_elsewhere", "owner")
    code, result, _ = cli(project, "run", "claim", "trip", *other)
    assert code != 0 and result["error"]["code"] == "claimed_by_other"
    assert inspect() == ("held_elsewhere", "owner")
    assert cli(project, "run", "release", "trip", *SESSION)[0] == 0
    assert inspect() == ("released", None)
    assert cli(project, "run", "claim", "trip", *other)[0] == 0
    assert inspect() == ("owned", "relief")
