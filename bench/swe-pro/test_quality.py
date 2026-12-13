"""Tests for the patch-quality measures and the three-arm summary helpers (no Harbor)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import quality  # noqa: E402
import run_swe_pro  # noqa: E402
import summarize  # noqa: E402

GOLD = """diff --git a/lib/a.py b/lib/a.py
--- a/lib/a.py
+++ b/lib/a.py
@@ -1,2 +1,2 @@
-x = 1
+x = 2
diff --git a/tests/test_a.py b/tests/test_a.py
--- a/tests/test_a.py
+++ b/tests/test_a.py
@@ -1 +1,2 @@
+assert True
"""


def _model(extra: str = "") -> str:
    return ("diff --git a/lib/a.py b/lib/a.py\n--- a/lib/a.py\n+++ b/lib/a.py\n@@ -1 +1,3 @@\n"
            "-x = 1\n+# set x\n+x = 2\n" + extra)


def test_parse_counts_added_and_removed_lines():
    files = quality.parse(GOLD)
    assert (len(files["lib/a.py"]["added"]), files["lib/a.py"]["removed"]) == (1, 1)


def test_test_files_are_kept_apart():
    assert quality.measure(GOLD, GOLD)["test_files_changed"] == 1


def test_comment_lines_are_counted():
    assert quality.measure(_model(), GOLD)["comment_lines_added"] == 1


def test_size_ratio_is_against_gold_code_lines_only():
    assert quality.measure(_model(), GOLD)["size_ratio"] == 1.5


def test_files_outside_gold_are_listed():
    extra = "diff --git a/lib/b.py b/lib/b.py\nnew file mode 100644\n--- /dev/null\n+++ b/lib/b.py\n@@ -0,0 +1 @@\n+y = 3\n"
    assert quality.measure(_model(extra), GOLD)["files_outside_gold"] == ["lib/b.py"]


def test_debug_output_makes_a_patch_unclean():
    extra = "diff --git a/web/x.js b/web/x.js\n--- a/web/x.js\n+++ b/web/x.js\n@@ -1 +1,2 @@\n+console.log(1)\n"
    assert not quality.clean(quality.measure(_model(extra), GOLD))


def test_bloat_over_three_times_gold_is_unclean():
    big = "".join(f"+v{i} = {i}\n" for i in range(10))
    diff = "diff --git a/lib/a.py b/lib/a.py\n--- a/lib/a.py\n+++ b/lib/a.py\n@@ -1 +1,10 @@\n" + big
    assert not quality.clean(quality.measure(diff, GOLD))


def test_a_patch_without_gold_is_judged_on_markers_only():
    assert quality.clean(quality.measure(_model(), None))


def test_todo_marker_makes_a_patch_unclean():
    assert not quality.clean(quality.measure(_model("+# TODO: later\n"), GOLD))


def test_escalation_flags_a_larger_model_than_the_session():
    assert summarize.escalated("claude-sonnet-5-5", ["claude-sonnet-5-5", "claude-opus-5-5"])


def test_haiku_subagents_are_not_escalation():
    assert not summarize.escalated("claude-sonnet-5-5", ["claude-sonnet-5-5", "claude-haiku-5-5"])


def _row(arm: str, task: str, reward: float, **extra) -> dict:
    base = {"arm": arm, "task": task, "trial": f"{task}-{arm}", "run": "r", "reward": reward,
            "exception": False, "plugin_loaded": True, "plugins_ok": True, "clean_resolved": reward == 1.0}
    return {**base, **extra}


def test_pstack_trial_needs_the_plugin_loaded():
    assert not summarize.valid(_row("pstack", "t", 1.0, plugin_loaded=False))


def test_escalated_trial_is_invalid():
    assert not summarize.valid(_row("baseline", "t", 1.0, escalated=True))


def test_pairs_any_two_arms():
    rows = [_row("baseline", "t", 0.0), _row("pstack", "t", 1.0)]
    assert summarize.paired(rows, "baseline", "pstack") == [(False, True)]


def test_clean_outcome_pairs_on_clean_resolved():
    rows = [_row("factory", "t", 1.0), _row("pstack", "t", 1.0, clean_resolved=False)]
    ok = dict(summarize.OUTCOMES)["clean resolved"]
    assert summarize.paired(rows, "factory", "pstack", ok) == [(True, False)]


def test_rotation_changes_which_arm_runs_first():
    arms = ["baseline", "factory", "pstack"]
    assert [run_swe_pro.rotate(arms, i)[0] for i in range(3)] == arms


def test_runner_knows_the_pstack_arm():
    assert run_swe_pro.ARMS["pstack"] == "arms:PstackClaude"


def test_blind_letters_hide_the_arm_order():
    import blind
    trials = [{"trial": f"t-{arm}", "arm": arm} for arm in ("baseline", "factory", "pstack")]
    got = [r["arm"] for _, r in blind.letters("task-1", trials)]
    assert sorted(got) == ["baseline", "factory", "pstack"] and [l for l, _ in blind.letters("task-1", trials)] == ["A", "B", "C"]


def test_blind_packet_names_no_arm():
    import blind
    text = blind.packet("task-1", "Fix it.", [("A", "+x"), ("B", "+y")])
    assert not any(arm in text for arm in ("baseline", "factory", "pstack"))


def test_reliability_counts_tasks_resolved_in_every_pass():
    rows = [{**_row("pstack", "t", 1.0), "run": "r1"}, {**_row("pstack", "t", 1.0), "run": "r2", "trial": "x"},
            {**_row("pstack", "u", 1.0), "run": "r1", "trial": "y"}, {**_row("pstack", "u", 0.0), "run": "r2", "trial": "z"}]
    assert "| pstack | 2 | 1 | 1 | 0 | 1 |" in summarize.reliability_table(rows)


def test_judge_maps_letters_to_arm_totals():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import judge
    out = json.dumps({"result": 'ok {"scores": {"A": [5,5,5,5,5], "B": [1,1,1,1,1]}, "rank": ["A","B"]}'})
    verdict = judge.parse_verdict(out)
    assert judge.to_arms(verdict, {"A": "pstack", "B": "baseline"}) == {"pstack": 25, "baseline": 5}


def test_judge_rejects_text_without_scores():
    import judge
    assert judge.parse_verdict(json.dumps({"result": "no json here"})) is None


def test_judge_sign_test_counts_task_wins():
    import judge
    lines = judge.compare({"t": {"baseline": 10, "factory": 20}, "u": {"baseline": 12, "factory": 12}})
    assert lines[0].startswith("- baseline vs factory: 2 tasks, baseline higher 0, factory higher 1")
