"""Separate product scope, job state and evidence that travels with a patch."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

from test_assignment import BRIEF, SESSION, record, start

STUDY = Path(__file__).resolve().parents[1] / "docs/paper/research/turnover"


@pytest.fixture(scope="module")
def report():
    result = subprocess.run([sys.executable, "-B", str(STUDY / "replay.py")],
                            capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_decision_is_recoverable_without_exposing_it_in_status(cli, project):
    start(cli, project)
    job = ("run", "job", "trip", *SESSION, "--job", "daily", "--state", "started")
    assert cli(project, *job)[1]["recorded"]
    assert record(cli, project)[1]["recorded"]
    assert not cli(project, "assignment", "trip", *SESSION)[1]["local_stale"]
    ruling = "Withdraw the transfer table. Keep the remaining checks."
    assert cli(project, "intent", "append", "--type", "decision", "--source", "prompt", "--text", ruling)[0] == 0
    assert cli(project, "assignment", "trip", *SESSION)[1]["local_stale"]
    assert cli(project, "assignment", "trip", *SESSION, "--export")[1]["error"]["code"] == "stale_assignment"
    assert cli(project, "run", "release", "trip", *SESSION)[0] == 0
    status = cli(project, "status", "--work", "--session", "relief", "--ticket", "trip")[1]
    assert ruling not in json.dumps(status)
    assert status["runs"][0]["jobs"]["started_without_exit"] == ["daily"]
    brief = cli(project, "assignment", "trip", "--session", "relief")[1]
    assert brief["execution"] != "owned" and brief["local_stale"]
    assert brief["local"]["brief"]["remaining"] == BRIEF["remaining"]
    assert ruling in [i["text"] for i in cli(project, "intent", "show")[1]["active"]]


def test_four_views_cannot_identify_a_withdrawal_in_these_pairs(report):
    assert report["pairs"] == [["elm", "fir"], ["pine", "birch"]]
    assert report["best_without_intent"] == 5
    assert report["intent_reads_for_withdrawals"] == 2


def test_edits_waits_and_observed_authority(report):
    assert report["first_actions"] == 7 and report["held_open_changes"] == 2
    assert report["waits"] == 3 and report["claimed_edits"] == 4
    assert report["local_product_offers"] == 4


def test_terminal_receipt_and_comparison_are_distinct(report):
    assert report["delivery_differences"] == {"oak": [3], "maple": [2, 7]}
    assert report["old_notes_after_exit"] == 2


def test_replay_does_not_count_restoring_an_input_as_first_delivery(report):
    assert report["clean_pass"] == ["elm", "oak", "pine"]
    assert report["clean_fail"] == ["maple"]
    assert report["restored"] == ["maple"]
