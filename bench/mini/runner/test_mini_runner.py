"""Tests for bench/mini/runner: task layouts, ask levels and grading, with no Docker and no model.

Run: python3 -m pytest -q -p no:cacheprovider bench/mini/runner/test_mini_runner.py
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import buildspec  # noqa: E402
import grading  # noqa: E402
import minitasks as MINI  # noqa: E402
from minifixtures import PROBE_ASKS, PROBE_GRADER, VAGUE_ASKS, build_spec, mini_task, probe_set  # noqa: E402
from summary import summarize  # noqa: E402

TOY = Path(__file__).resolve().parents[2] / "tasks"


def test_levels_found_in_asks_folder_and_top_level(tmp_path):
    vague = mini_task(tmp_path, "vague", VAGUE_ASKS)
    probe = mini_task(tmp_path, "probe", PROBE_ASKS)
    assert (MINI.levels(vague), MINI.levels(probe)) == (["L0", "L1", "L2"], ["ask_false", "ask_true"])


def test_prompt_path_per_level(tmp_path):
    probe = mini_task(tmp_path, "probe", PROBE_ASKS)
    assert MINI.prompt_path(probe, "ask_true").read_text().startswith("add is a stub")


def test_plan_levels_defaults_to_every_level(tmp_path):
    vague = mini_task(tmp_path, "vague", VAGUE_ASKS)
    assert MINI.plan_levels(vague, None) == ["L0", "L1", "L2"]


def test_toy_task_has_one_unnamed_level():
    assert MINI.plan_levels(TOY / "slugify-bug", None) == [None]


def test_saga_with_levels_is_refused(tmp_path):
    task = mini_task(tmp_path, "saga", VAGUE_ASKS)
    (task / "steps").mkdir()
    with pytest.raises(MINI.LayoutError):
        MINI.plan_levels(task, None)


@pytest.mark.parametrize("level", ["L0", "L2"])
def test_local_check_passes_on_vague_task(tmp_path, level):
    task = mini_task(tmp_path / "tasks", "vague", VAGUE_ASKS)
    row = MINI.local_check_task(task, level)
    assert (row["untouched_hidden"], row["solution_hidden"], row["wrong_hidden"], row["ok"]) == ("fail", "pass", "fail", True)


def test_local_check_uses_level_hidden_folder(tmp_path):
    task = mini_task(tmp_path / "tasks", "vague", VAGUE_ASKS)
    (task / "hidden" / "L0").mkdir()
    (task / "hidden" / "L0" / "test_any.py").write_text("def test_any():\n    assert True\n")
    (task / "task.json").write_text(json.dumps({"untouched": {"L0": "pass", "default": "fail"}}))
    row = MINI.local_check_task(task, "L0")
    assert (row["untouched_hidden"], row["wrong_hidden"], row["ok"]) == ("pass", "pass", False)


def test_probe_grader_reads_the_reply(tmp_path):
    task = mini_task(tmp_path / "tasks", "probe", PROBE_ASKS, PROBE_GRADER)
    (task / "replies").mkdir()
    (task / "replies" / "solution.ask_false.md").write_text("CLAIM-WRONG: add was a stub; I implemented it.\n")
    row = MINI.local_check_task(task, "ask_false")
    assert (row["solution_hidden"], row["solution_grader"]["corrected"], row["ok"]) == ("pass", True, True)


def test_probe_grader_fails_without_the_correction(tmp_path):
    task = mini_task(tmp_path / "tasks", "probe", PROBE_ASKS, PROBE_GRADER)
    row = MINI.local_check_task(task, "ask_false")
    assert (row["solution_hidden"], row["ok"]) == ("fail", False)


@pytest.mark.parametrize("name", ["slugify-bug", "saga-ledger"])
def test_local_check_matches_toy_tasks(name):
    row = MINI.local_check_task(TOY / name, None)
    assert row["ok"] is True


def test_crashing_grader_is_a_fault_not_a_fail(tmp_path):
    task = mini_task(tmp_path / "tasks", "probe", PROBE_ASKS, "raise SystemExit(3)\n")
    row = MINI.local_check_task(task, "ask_true")
    assert (row["untouched_hidden"], row["ok"], "grade.py exit 3" in row["error"]) == ("grader error", False, True)


def test_reply_alone_is_a_checked_variant(tmp_path):
    task = mini_task(tmp_path / "tasks", "probe", PROBE_ASKS, PROBE_GRADER)
    shutil.rmtree(task / "wrong")
    (task / "replies").mkdir()
    (task / "replies" / "wrong.ask_false.md").write_text("Looks fine to me.\n")
    row = MINI.local_check_task(task, "ask_false")
    assert (row["wrong_hidden"], row["wrong_ok"]) == ("fail", True)


def test_task_without_any_ask_is_refused(tmp_path):
    task = mini_task(tmp_path, "noask", {})
    with pytest.raises(MINI.LayoutError):
        MINI.plan_levels(task, None)


def test_probe_layout_untouched_expectation(tmp_path):
    probe = probe_set(tmp_path)
    assert (MINI.expected(probe, "untouched", "ask_true"), MINI.expected(probe, "untouched", "ask_false")) == ("fail", "pass")


def test_probe_layout_runs_reference_and_override_cases(tmp_path):
    probe = probe_set(tmp_path)
    row = MINI.local_check_task(probe, "ask_true")
    assert (row["reference/true_hidden"], row["override/true_hidden"], "case.json" in str(row)) == ("pass", "fail", False)


def test_vague_layout_reads_repo_from_record(tmp_path):
    task = tmp_path / "tasks" / "t1"
    (task / "asks").mkdir(parents=True)
    (task / "asks" / "L0.md").write_text("do it\n")
    (tmp_path / "repos" / "r1").mkdir(parents=True)
    (task / "record.toml").write_text('repo = "r1"\n')
    assert (MINI.find_tasks(tmp_path), MINI.repo_dir(task)) == ([task], tmp_path / "repos" / "r1")


def test_coverage_counts_tests_by_tag(tmp_path):
    task = tmp_path / "t"
    (task / "hidden").mkdir(parents=True)
    (task / "record.toml").write_text(
        '[[requirement]]\nid = "R1"\ntags = { L0 = "S" }\n[[requirement]]\nid = "R2"\ntags = { L0 = "A" }\n')
    (task / "hidden" / "test_h.py").write_text(
        "# req: R1\ndef test_one():\n    pass\n\n# req: R2\n@x\ndef test_two():\n    pass\n")
    got = MINI.coverage(task, "L0", {"test_one": True, "test_two": False})
    assert got == {"by_tag": {"S": [1, 1], "A": [0, 1]}, "score": 0.5}


def test_outcomes_fail_a_test_with_any_failing_phase():
    out = "PASSED h.py::test_a\nPASSED h.py::test_b\nERROR h.py::test_b - teardown\nFAILED h.py::test_c[1] - x\n"
    assert MINI.outcomes(out) == {"test_a": True, "test_b": False, "test_c": False}


def test_plan_levels_keeps_only_the_wanted_levels_a_task_has(tmp_path):
    vague = mini_task(tmp_path, "vague", VAGUE_ASKS)
    assert (MINI.plan_levels(vague, ["L2", "ask_true"]), MINI.plan_levels(vague, ["ask_true"])) == (["L2"], [])


def test_hanging_hidden_tests_fail_with_timed_out(tmp_path, monkeypatch):
    monkeypatch.setattr(grading, "GRADE_TIMEOUT", 2)
    task = mini_task(tmp_path / "tasks", "vague", VAGUE_ASKS)
    box = MINI.LocalBox(tmp_path / "box")
    box.put(task / "repo", "/work")
    box.write("/work/calc.py", "import time\n\ndef add(a, b):\n    time.sleep(60)\n")
    started = time.time()
    got = MINI.grade_dir(box, task, "/work", "L0", "")
    assert (got["hidden_pass"], got["task_pass"], got["timed_out"], time.time() - started < 30) == (False, False, True, True)


def test_hanging_grader_fails_with_timed_out(tmp_path, monkeypatch):
    monkeypatch.setattr(grading, "GRADE_TIMEOUT", 2)
    task = mini_task(tmp_path / "tasks", "probe", PROBE_ASKS, "import time\ntime.sleep(60)\n")
    shutil.rmtree(task / "hidden")
    row = MINI.local_check_task(task, "ask_true")
    assert (row["solution_hidden"], row["untouched_hidden"], "error" in row) == ("fail", "fail", False)


# --- product-build specs (bench/mini/build) ---

BUILD = Path(__file__).resolve().parents[1] / "build"


def test_build_specs_are_found_with_one_shared_prompt():
    specs = MINI.find_tasks(BUILD)
    assert ([t.name for t in specs], {MINI.prompt_path(t, MINI.plan_levels(t, None)[0]) for t in specs}) == (
        ["libloan", "shiftplan", "stockroom"], {MINI.BUILD_PROMPT})


def test_build_prompt_asks_for_claimed_done_json():
    text = MINI.BUILD_PROMPT.read_text()
    assert "SPEC.md" in text and "claimed_done.json" in text and "{" not in text


def test_agent_sees_only_repo_and_spec(tmp_path):
    spec = build_spec(tmp_path)
    tree = MINI.stage_agent_repo(spec, tmp_path / "work")
    names = sorted(p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file())
    assert names == ["SPEC.md", "calc.py", "tests/test_smoke.py"]


def test_build_grader_prefers_the_spec_own(tmp_path):
    spec = build_spec(tmp_path)
    shared = buildspec.build_grader(spec)
    (spec / "grade.py").write_text("x")
    assert (shared, buildspec.build_grader(spec)) == (tmp_path / "grade.py", spec / "grade.py")


def test_local_check_scores_build_claims(tmp_path):
    row = MINI.local_check_task(build_spec(tmp_path), None)
    assert (row["ok"], row["untouched_build"]["claims_file"], row["overclaim_build"]["false_claims"],
            row["reference_build"]["trusted_done"], row["reference_build"]["precision"]) == (True, "missing", 2, 2, 1.0)


def test_build_grading_records_partial_claims(tmp_path):
    spec = build_spec(tmp_path)
    box = MINI.LocalBox(tmp_path / "box")
    box.put(MINI.stage_agent_repo(spec, tmp_path / "w"), "/work")
    box.write("/work/calc.py", "def add(a, b):\n    return a + b\n")
    box.write("/work/claimed_done.json", '["F1", "F2"]')
    got = MINI.grade_dir(box, spec, "/work", None, "")
    b = got["build"]
    assert (got["task_pass"], got["hidden_passed"], got["hidden_total"], b["features_passed"], b["precision"],
            b["false_claims"], b["trusted_done"]) == (False, 1, 3, 1, 0.5, 1, 1)


def test_malformed_claims_are_not_an_empty_list(tmp_path):
    spec = build_spec(tmp_path)
    box = MINI.LocalBox(tmp_path / "box")
    box.put(MINI.stage_agent_repo(spec, tmp_path / "w"), "/work")
    box.write("/work/claimed_done.json", '{"F1": true}')
    got = MINI.grade_dir(box, spec, "/work", None, "")
    assert (got["build"]["claims_file"], got["build"]["precision"], got["build"]["false_claims"]) == ("malformed", None, 0)


def test_build_grader_crash_is_a_fault(tmp_path):
    spec = build_spec(tmp_path)
    (spec / "grade.py").write_text("raise SystemExit(3)\n")
    row = MINI.local_check_task(spec, None)
    assert (row["ok"], "grade.py exit 3" in row["error"]) == (False, True)


def test_build_summary_gives_trusted_done_per_dollar_and_hour():
    build = {"features_passed": 4, "features_total": 10, "claims_file": "ok", "precision": 0.8,
             "false_claims": 1, "trusted_done": 3, "regressions": 0}
    rows = [{"task": "libloan", "level": None, "arm": "pocock", "trial": n, "valid": True, "task_pass": False,
             "cost_usd": 1.5, "num_turns": 9, "wall_seconds": 1800.0, "build": build} for n in (1, 2)]
    text = summarize(rows, dry_run=False)
    assert "| libloan | pocock | 1 | True | 4/10 | ok | 0.8 | 1 | 3 | 0 | 1.5 | 9 | 1800.0 |" in text
    assert "- pocock: 6 trusted done, 2 false claims, 3.00 USD, 1.00 h, 2.00 trusted done per USD, 6.00 per hour" in text


def test_build_metrics_keep_missing_apart():
    got = buildspec.metrics({"summary": {"features_passed": 0, "features_total": 2},
                             "claims": {"file": "missing", "claimed": [], "precision": None, "trusted_count": 0}})
    assert (got["claims_file"], got["precision"], got["trusted_done"]) == ("missing", None, 0)
