"""Check the manual comparison card with invented observations only."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parents[1] / "docs/paper/research/hour"


def run_card(tmp_path, row=None):
    argv = [sys.executable, "-B", str(HERE / "score.py")]
    if row is not None:
        path = tmp_path / "pair.json"
        path.write_text(json.dumps({"schema": 1, "runs": {"A": row, "B": row}}))
        argv.append(str(path))
    return subprocess.run(argv, cwd=tmp_path, capture_output=True, text=True)


def example():
    row = json.loads((HERE / "blank.json").read_text())["runs"]["A"]
    row.update(active_s=600, setup_active_s=100, review_s=30)
    for key in ("first", "m40", "m60"):
        row[key].update(commit="edab123", protected="++", core="++++++++")
    row["first"]["observed_s"] = 900
    row["m60"]["change"] = "++++"
    return row


def test_materials_and_retention_without_a_composite_score(tmp_path):
    digest = json.loads(run_card(tmp_path).stdout)["materials"]
    row = example()
    row["m40"]["core"] = "-+++++++"
    row["m60"]["core"] = "++-++++?"
    result = json.loads(run_card(tmp_path, row).stdout)
    assert result["materials"] == digest
    arm = result["runs"]["A"]
    assert arm["regressions"] == ["G"] and arm["retention_unknown"] == ["M"]
    assert len(arm["retained"]) == 5 and "V" not in arm["retained"]
    assert arm["total_attention_s"] == 630 and arm["m60"]["change_passes"] == 4


@pytest.mark.parametrize("mark,expected", [("+-", "protected failure"), ("+?", "protected unknown")])
def test_protection_can_block_a_full_feature_set(tmp_path, mark, expected):
    row = example()
    row["m60"]["protected"] = mark
    arm = json.loads(run_card(tmp_path, row).stdout)["runs"]["B"]
    assert arm["final_status"] == expected and arm["m60"]["core_passes"] == 8


def test_bad_times_or_early_policy_credit_are_refused(tmp_path):
    row = example()
    row["active_s"] = 3601
    assert run_card(tmp_path, row).returncode != 0
    row = example()
    row["first"]["observed_s"] = 100
    assert run_card(tmp_path, row).returncode != 0
    row["first"]["core"] = "+++?++++"
    assert run_card(tmp_path, row).returncode == 0
