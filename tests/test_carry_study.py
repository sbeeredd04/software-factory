"""Check the portability study's distinctions without launching any applications."""
import json
from pathlib import Path
import runpy

import pytest

HERE = Path(__file__).resolve().parents[1] / "docs/paper/research/carry"


@pytest.fixture
def study():
    return (runpy.run_path(str(HERE / "replay.py"))["recount"],
            json.loads((HERE / "observations.json").read_text(encoding="utf-8")))


def test_process_status_cannot_stand_in_for_the_verdict(study):
    row = study[0](study[1])
    assert (row["zero_exits"], row["verified"], row["sealed"]) == (11, 9, 7)
    assert row["sealed_full_pass"] == 4
    assert row["loose_refused"] == 2


def test_missing_documented_input_is_separate_from_an_omission(study):
    row = study[0](study[1])
    assert row["ignored_escapes"] == row["repaired"] == 2
    assert row["preparation_needed"] == row["provisioned"] == 2


def test_new_tests_do_not_certify_existing_checks(study):
    row = study[0](study[1])
    assert row["missed_by_focus"] == ["studio/incorrect", "studio/inherited"]
    assert row["also_failed_before"] == ["studio/inherited"]


@pytest.mark.parametrize("field,value", [
    ("passed", 0), ("skipped", 1), ("head", "other"), ("provided", False),
])
def test_reject_incomplete_or_mismatched_provisioned_evidence(study, field, value):
    recount, data = study
    data["studies"]["deck"]["cases"]["provisioned"]["full"][field] = value
    with pytest.raises(ValueError):
        recount(data)


def test_fresh_offer_cannot_use_the_old_pass(study):
    recount, data = study
    assert recount(data)["bike_exits"] == [0, 1, 0]
    data["transfer"]["copy_corrected"]["head"] = data["transfer"]["head"]
    with pytest.raises(ValueError):
        recount(data)
