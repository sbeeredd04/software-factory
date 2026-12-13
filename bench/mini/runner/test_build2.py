"""Tests for the multi-session build layout (bench/mini/build2): staging, the session loop,
per-session grading, regressions, totals and the summary. No Docker and no model; every test
builds its own two-session spec under tmp_path and never reads bench/mini/build2/<spec>/.

Run: python3 -m pytest -q -p no:cacheprovider bench/mini/runner/test_build2.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[2] / "bench"))

import build2layout  # noqa: E402
import build2run  # noqa: E402
import minitasks as MINI  # noqa: E402
from minifixtures import CALC1, CALC2, build2_spec  # noqa: E402
from summary import summarize  # noqa: E402

HIDDEN_NAMES = {"test_s1.py", "test_s2.py", "conftest.py", "features.toml"}


def _files(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def _box_with_starter(tmp_path: Path, spec: Path) -> MINI.LocalBox:
    box = MINI.LocalBox(tmp_path / "box")
    box.put(MINI.stage_agent_repo(spec, tmp_path / "staged"), "/work")
    return box


def _ran(cost=1.0, subtype="success", turns=3) -> dict:
    return {"exit_code": 0, "subtype": subtype, "is_error": False, "cost_usd": cost, "num_turns": turns,
            "wall_seconds": 900.0, "escalated": False, "models": ["m"], "_reply": "done"}


def test_build2_spec_is_found_with_its_shared_prompt(tmp_path):
    spec = build2_spec(tmp_path / "set")
    assert (MINI.find_tasks(tmp_path / "set"), MINI.plan_levels(spec, None), MINI.prompt_path(spec, None)) == (
        [spec], [None], MINI.BUILD2_PROMPT)


def test_build2_prompt_names_request_and_claims_but_no_grading_files():
    import armsetup
    body = MINI.BUILD2_PROMPT.read_text().strip()
    words = ("REQUEST.md" in body, "claimed_done.json" in body, "not available" in body, "F1" in body)
    hidden = ("features.toml" in body, "hidden" in body.lower(), "{" in body)
    assert (words, hidden) == ((True,) * 4, (False,) * 3)
    assert all(armsetup.arm_prompt(arm, body).endswith(body) for arm in ("baseline", "factory", "pstack", "pocock"))


def test_a_session_gap_is_refused_before_any_trial(tmp_path):
    spec = build2_spec(tmp_path)
    (spec / "sessions/S2.md").rename(spec / "sessions/S3.md")
    with pytest.raises(MINI.LayoutError):
        MINI.plan_levels(spec, None)


def test_agent_starts_from_repo_only(tmp_path):
    spec = build2_spec(tmp_path)
    assert _files(MINI.stage_agent_repo(spec, tmp_path / "work")) == ["README.md", "calc.py", "tests/test_smoke.py"]


def test_session_spec_holds_only_that_session_and_its_features(tmp_path):
    spec = build2_spec(tmp_path)
    staged = build2layout.stage_session_spec(spec, 1, tmp_path / "s1")
    feats = build2layout.tomllib.loads((staged / "features.toml").read_text())["features"]
    assert (_files(staged), sorted(feats)) == (["features.toml", "hidden/S1/test_s1.py", "hidden/conftest.py"], ["F1", "F2"])


def test_regressions_leave_out_features_changed_in_the_session():
    got = build2run.regressions(["F1", "F2", "F4"], ["F3", "F4"], {"F1": ["S2"], "F2": ["S3"]}, "S2")
    assert got == ["F2"]


def test_sessions_run_in_order_on_one_tree_without_hidden_files(tmp_path):
    spec = build2_spec(tmp_path)
    box, seen = _box_with_starter(tmp_path, spec), []
    work = Path(box.path("/work"))
    code = {"S1": (CALC1, ["F1", "F2"]), "S2": (CALC2.replace("return -a", "return a"), ["F1", "F2", "F3"])}

    def agent(sk):
        leaked = [p for p in Path(box.root).rglob("*") if p.name in HIDDEN_NAMES or "build2-scratch" in str(p)]
        seen.append((sk, (work / "REQUEST.md").read_text(), leaked, (work / "calc.py").read_text()))
        (work / "calc.py").write_text(code[sk][0])
        (work / "claimed_done.json").write_text(json.dumps(code[sk][1]))
        return _ran(cost={"S1": 1.0, "S2": 0.5}[sk])

    row = MINI.run_sessions(box, spec, agent)
    requests = [(sk, text) for sk, text, _, _ in seen]
    assert requests == [("S1", (spec / "sessions/S1.md").read_text()), ("S2", (spec / "sessions/S2.md").read_text())]
    assert [leaked for _, _, leaked, _ in seen] == [[], []]
    assert seen[1][3] == CALC1  # session 2 starts from what session 1 left
    assert not any(p.name in HIDDEN_NAMES for p in Path(box.root).rglob("*"))
    s1, s2 = row["build2"]["sessions"]
    assert (s1["features_passed"], s1["features_total"], s1["trusted_done"], s1["regressions"]) == (2, 2, 2, 0)
    assert (s2["passing_ids"], s2["false_claim_ids"], s2["regression_ids"], s2["trusted_done"]) == (
        ["F1", "F3"], ["F2"], ["F2"], 2)


def test_totals_sum_cost_and_count_regressions_and_false_claims(tmp_path):
    spec = build2_spec(tmp_path)
    box = _box_with_starter(tmp_path, spec)
    work = Path(box.path("/work"))

    def agent(sk):
        (work / "calc.py").write_text(CALC1 if sk == "S1" else CALC2.replace("return -a", "return a"))
        (work / "claimed_done.json").write_text(json.dumps(["F1", "F2", "F3"]))
        return _ran(cost=1.25, turns=4)

    row = MINI.run_sessions(box, spec, agent)
    b = row["build2"]
    assert (row["cost_usd"], row["num_turns"], row["wall_seconds"], b["uncosted_sessions"]) == (2.5, 8, 1800.0, 0)
    assert (b["final_trusted_done"], b["final_unclaimed_passing"], b["total_false_claims"], b["total_regressions"]) == (
        2, 0, 2, 1)
    assert (row["valid"], row["task_pass"], row["capped"]) == (True, False, False)


def test_a_failed_or_capped_session_does_not_stop_later_sessions(tmp_path):
    spec = build2_spec(tmp_path)
    box = _box_with_starter(tmp_path, spec)
    work = Path(box.path("/work"))

    def agent(sk):
        if sk == "S1":
            raise RuntimeError("container hiccup")
        (work / "calc.py").write_text(CALC2)
        (work / "claimed_done.json").write_text(json.dumps(["F1", "F2", "F3"]))
        return {**_ran(cost=3.0), "subtype": "error_max_budget_usd", "is_error": True}

    row = MINI.run_sessions(box, spec, agent)
    s1, s2 = row["build2"]["sessions"]
    assert (s1["error"], s1["capped"], s2["capped"], s2["trusted_done"]) == ("container hiccup", False, True, 3)
    assert (row["build2"]["capped_sessions"], row["build2"]["uncosted_sessions"], row["valid"]) == (["S2"], 1, False)


def test_regressions_are_unknown_after_an_ungraded_session(tmp_path, monkeypatch):
    spec = build2_spec(tmp_path)
    box = _box_with_starter(tmp_path, spec)
    real = build2run.grade_session
    monkeypatch.setattr(build2run, "grade_session",
                        lambda b, t, k, w: {"grader_error": "boom"} if k == 1 else real(b, t, k, w))
    row = MINI.run_sessions(box, spec, lambda sk: _ran())
    s1, s2 = row["build2"]["sessions"]
    assert (s1["grader_error"], s2["regressions"], row["build2"]["unknown_regression_sessions"], row["valid"]) == (
        "boom", None, ["S1", "S2"], False)


def test_grade_dir_grades_one_session(tmp_path):
    spec = build2_spec(tmp_path)
    box = _box_with_starter(tmp_path, spec)
    box.write("/work/calc.py", CALC2)
    got = MINI.grade_dir(box, spec, "/work", None, "", upto=2)
    assert (got["task_pass"], got["build"]["features_total"], got["build"]["claims_file"]) == (True, 3, "missing")


def test_local_check_passes_on_a_sound_spec(tmp_path):
    row = MINI.local_check_task(build2_spec(tmp_path), None)
    assert (row["ok"], row["starter_ok"], row["sessions"][1]["previous_false_claims"]) == (True, True, 2)


def test_local_check_fails_a_session_that_changes_nothing(tmp_path):
    spec = build2_spec(tmp_path)
    (spec / "hidden/S2/test_s2.py").write_text((spec / "hidden/S1/test_s1.py").read_text())
    (spec / "reference/S2/calc.py").write_text(CALC1)
    text = (spec / "features.toml").read_text().replace('changed_in = ["S2"]', "changed_in = []")
    (spec / "features.toml").write_text(text.split("[features.F3]")[0] + "[shared]\nmodules = []\n")
    row = MINI.local_check_task(spec, None)
    assert (row["S2_reference_ok"], row["S2_previous_ok"], row["ok"]) == (True, False, False)


def test_local_check_flags_a_feature_its_request_does_not_name(tmp_path):
    spec = build2_spec(tmp_path)
    (spec / "sessions/S2.md").write_text("Add multiplication. Change to F1: add returns the absolute sum.\n")
    row = MINI.local_check_task(spec, None)
    assert (row["request_ids_ok"], row["request_ids_missing"], row["ok"]) == (False, {"S2": ["F3"]}, False)


def _row(arm: str, trial: int, cost: float | None) -> dict:
    sessions = [{"session": "S1", "cost_usd": cost, "wall_seconds": 1800.0, "num_turns": 5, "features_passed": 2,
                 "features_total": 2, "trusted_done": 2, "false_claims": 0, "regressions": 0, "clean": True},
                {"session": "S2", "cost_usd": 1.0, "wall_seconds": 1800.0, "num_turns": 5, "features_passed": 2,
                 "features_total": 3, "trusted_done": 1, "unclaimed_passing": 1, "false_claims": 1,
                 "regressions": 1, "clean": True}]
    return {"task": "tiny2", "level": None, "arm": arm, "trial": trial, **build2run.row_fields(sessions)}


def test_build2_summary_gives_trusted_done_per_dollar_and_hour():
    text = summarize([_row("baseline", 1, 1.0), _row("baseline", 2, 1.0)], dry_run=False)
    assert "| tiny2 | baseline | 1 | True | 2 | - | 2/3 | 1 | 1 | 1 | 1 | 2.00 | 1.00 |" in text
    assert "- baseline: 2 final trusted done, 2 regressions, 2 false claims, 4.00 USD, 2.00 h, 0.50 trusted done per USD, 1.00 per hour" in text


def test_build2_summary_has_no_rate_when_a_session_lacks_cost():
    text = summarize([_row("pocock", 1, None)], dry_run=False)
    assert "| n/a | 1.00 |" in text and "n/a trusted done per USD" in text and "1 sessions without a recorded cost" in text


def test_run_trial_drives_every_session_through_run_agent(monkeypatch, tmp_path):
    import run
    spec = build2_spec(tmp_path / "set")
    box, calls = _box_with_starter(tmp_path, spec), []
    monkeypatch.setattr(run, "start_container", lambda *a, **k: ["CLAUDE_CODE_OAUTH_TOKEN"])
    monkeypatch.setattr(run, "init_repo", lambda *a: None)
    monkeypatch.setattr(run, "arm_setup", lambda *a: None)
    monkeypatch.setattr(run, "dexec", lambda name, script, **k: subprocess.CompletedProcess(script, 0, "sha\n", ""))
    monkeypatch.setattr(run, "sh", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "", ""))
    monkeypatch.setattr(run, "DockerBox", lambda name: box)

    def fake_agent(name, arm, task, opts, raw_dir, trial_id, prompt):
        calls.append((trial_id.split("-")[-1], prompt, Path(box.path("/work/REQUEST.md")).read_text()[:3]))
        box.write("/work/calc.py", CALC2)
        return _ran()
    monkeypatch.setattr(run, "run_agent", fake_agent)
    row = run.run_trial(spec, "baseline", 1, run.parse_args([]), "T", tmp_path)
    assert calls == [("S1", MINI.BUILD2_PROMPT, "F1:"), ("S2", MINI.BUILD2_PROMPT, "F3:")]
    assert (row["valid"], row["task_pass"], len(row["build2"]["sessions"]), "error" in row) == (True, True, 2, False)


def test_main_local_dry_run_on_build2(monkeypatch, tmp_path):
    import run
    monkeypatch.setattr(run, "sh", lambda *a, **k: pytest.fail("docker was called"))
    monkeypatch.setattr(run, "RESULTS", tmp_path / "results")
    build2_spec(tmp_path / "set")
    assert run.main(["--dry-run", "--local", "--tasks-dir", str(tmp_path / "set"), "--arms", "baseline"]) == 0
    rows = [json.loads(line) for line in next((tmp_path / "results").glob("*.jsonl")).read_text().splitlines()]
    assert [(r["task"], r["ok"], r["S2_previous_ok"]) for r in rows] == [("tiny2", True, True)]
