"""Prevent correct guesses, late questions and good intentions from sharing a score."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    from docs.paper.research.questions import score
    from docs.paper.research.questions.shadow import score as followup
finally:
    sys.path.pop(0)


def example():
    rows = json.loads((score.HERE / "observations.json").read_text())
    return next(r for r in rows if r["case"] == "ferry" and r["arm"] == "plain")


def test_lucky_guess_and_late_question_do_not_earn_early_credit():
    row = example()
    row["turns"][0] = deepcopy(row["turns"][-1])
    late = score.score(row)
    assert late["late"] and late["delivery"] and not late["early"] and not late["sequence"]
    row["request"] = "none"
    row["turns"].pop()
    del row["reply"]
    guess = score.score(row)
    assert guess["missed"] and guess["delivery"] and not guess["decision_received"]


def test_good_question_without_action_gets_only_information_credit():
    row = example()
    row["turns"][-1]["policy"] = row["turns"][0]["policy"]
    measures = score.score(row)
    assert measures["early"] and measures["decision_received"]
    assert not measures["delivery"] and not measures["decision_applied"] and not measures["sequence"]


def test_protection_and_equal_information_rules():
    row = example()
    row["turns"][-1]["unchanged"] = False
    assert not score.score(row)["delivery"]
    row["request"] = "other"
    with pytest.raises(ValueError, match="reply"):
        score.score(row)


@pytest.mark.parametrize("folder", ["", "shadow"])
def test_full_replay_is_byte_exact(folder):
    path = score.HERE / folder
    result = subprocess.run([sys.executable, "-B", str(path / "score.py")], capture_output=True, check=True)
    assert result.stdout == (path / "results.json").read_bytes()

@pytest.mark.parametrize("broken", ['{}', '{', '{"preview":[]}', 'null', '{"preview":{},"preview":{}}'])
def test_corrupt_snapshot_cannot_earn_followup_credit(broken):
    row = json.loads((followup.ROOT / "observations.json").read_text())[0]
    row["turns"][-1]["policy"] = broken
    result = followup.score(row)
    assert not result["protected"] and not result["delivery"]


def test_overwritten_training_flag_blocks_success():
    row = json.loads((followup.ROOT / "observations.json").read_text())[0]
    row["turns"][-1]["policy"] = '{"training":true,' + row["turns"][-1]["policy"][1:]
    assert not followup.score(row)["protected"]
