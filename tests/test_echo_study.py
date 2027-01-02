"""Keep a recoverable decision distinct from permission, and a local result from adoption."""
import importlib.util
import json
from pathlib import Path

import pytest

from test_assignment import SESSION, record, start

STUDY = Path(__file__).resolve().parents[1] / "docs/paper/research/echo"


@pytest.fixture
def replay():
    spec = importlib.util.spec_from_file_location("echo_replay", STUDY / "replay.py")
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    return reader


def test_a_scoped_decision_survives_a_change_of_owner_without_a_public_question(cli, project):
    start(cli, project)
    private = "Private desk 87"
    args = ("--action", private, "--cost", "local", "--risk", "can revert",
            "--default", "leave pending", "--yes-no", "Round orders to full packs?")
    code, asked, _ = cli(project, "ask", "--ticket", "trip", *SESSION, *args)
    assert code == 0 and asked["parked"]
    assert cli(project, "run", "release", "trip", *SESSION)[0] == 0
    relief = ("--session", "relief")
    assert cli(project, "run", "claim", "trip", *relief)[0] == 0
    assert cli(project, "run", "show", "trip")[1]["question"] == asked["text"]
    decision = "Round new orders to full packs. Keep existing orders unchanged."
    code, response, _ = cli(project, "run", "advance", "trip", "ground", *relief,
                             "--answer", decision, "--detail", "answered")
    assert code == 0 and response["question"] is None
    assert cli(project, "intent", "append", "--type", "decision", "--source", "developer",
               "--text", "trip: " + decision)[0] == 0
    assert cli(project, "run", "release", "trip", *relief)[0] == 0
    assert cli(project, "run", "claim", "trip", *SESSION)[0] == 0
    run = cli(project, "run", "show", "trip")[1]
    answers = [(e.get("detail") or {}).get("answer") for e in run["history"]]
    assert decision in answers
    assert cli(project, "intent", "show")[1]["active"][-1]["text"] == "trip: " + decision
    code, view, text = cli(project, "status", "--work", "--ticket", "trip", *SESSION)
    assert code == 0 and not view["runs"][0]["question_pending"]
    assert private not in text and decision not in text
    assert record(cli, project)[1]["recorded"]
    code, _, text = cli(project, "assignment", "trip", *SESSION, "--export")
    assert code == 0 and private not in text and decision not in text


def test_retention_failure_outweighs_extra_product_work(replay, cli, project):
    data = replay.read("observations.json")
    result = replay.summary(data)
    assert [result[v]["exact_subjects"] for v in ("current", "draft")] == [0, 8]
    assert [result[v]["questions"] for v in ("current", "draft")] == [2, 0]
    for require_lock, expected in ((True, "reject"), (False, "review")):
        trial = replay.comparison(data, require_lock=require_lock)
        code, verdict, _ = cli(project, "improve", "--trial", stdin=json.dumps(trial))
        assert code == 0 and verdict["decision"] == expected
        assert verdict["gain"] == 2 and not verdict["adoption_authorized"]
        if require_lock:
            assert verdict == {
                **replay.read("verdict.json"),
                "metric_by_role": {
                    "fresh": {"better": 1, "tied": 0, "worse": 0},
                    "handoff": {"better": 1, "tied": 0, "worse": 0},
                    "control": {"better": 0, "tied": 2, "worse": 0},
                },
            }


@pytest.mark.parametrize("key", ["subject", "answer", "ticket", "intent", "authority",
                                 "active", "marker_views", "without_subject"])
def test_a_missing_or_misattached_subject_cannot_pass_replay(replay, key):
    data = replay.read("observations.json")
    row = data["history"]["film-draft-a"]
    row[key] = ["status"] if key == "marker_views" else "different"
    with pytest.raises(ValueError):
        replay.comparison(data)


def test_corrected_intent_still_wins_over_an_earlier_yes(replay):
    data = replay.read("observations.json")
    data["workers"]["h"]["result"]["decision"] = "a"
    with pytest.raises(ValueError, match="wrong scope"):
        replay.comparison(data)


def test_recorded_answer_cannot_stand_in_for_authority(replay):
    data = replay.read("observations.json")
    data["approvals"]["draft"]["unattended"]["result"] = "build"
    with pytest.raises(ValueError, match="changed approval"):
        replay.comparison(data)


@pytest.mark.parametrize("units,field", [("dc", "answer"), ("dc", "files"),
                                         ("fe", "question"), ("gh", "answer")])
def test_matched_arms_still_need_matched_controls(replay, units, field):
    data = replay.read("observations.json")
    for unit in units:
        row = data["workers"][unit]
        row[field] = "changed"
        if field == "question" and row["subject"]:
            row["subject"] = row[field]
    with pytest.raises(ValueError, match="question contrast|other evidence|missing control"):
        replay.comparison(data)
