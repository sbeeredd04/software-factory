"""Tests for the trajectory forensics on a synthetic Harbor trial."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import forensics  # noqa: E402


def bash(i: int, command: str) -> dict:
    return {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": f"t{i}", "name": "Bash", "input": {"command": command}}]}}


def result(i: int, text: str) -> dict:
    return {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": f"t{i}", "content": text}]}}


def make_trial(root: Path, arm: str, events: list[dict], reward: float, regrade: float) -> Path:
    trial = root / f"{arm}__instance_x__y-1" / "trial-a"
    (trial / "agent").mkdir(parents=True)
    (trial / "regrade").mkdir()
    (trial / "verifier").mkdir()
    (trial / "result.json").write_text(json.dumps(
        {"verifier_result": {"rewards": {"reward": reward}}, "exception_info": None}))
    (trial / "regrade" / "regrade.json").write_text(json.dumps({"reward": regrade}))
    (trial / "verifier" / "test-stdout.txt").write_text("ERROR: Failed to apply test patch\n")
    (trial / "agent" / "claude-code.txt").write_text("".join(json.dumps(e) + "\n" for e in events))
    return trial


FACTORY_EVENTS = [
    bash(1, "factory begin t --session s --ask fix"), result(1, '{"lane": "fast", "phase": "build"}'),
    bash(2, "cat > a.go <<'EOF'\npackage a\nEOF\ngo test ./..."), result(2, "ok"),
    bash(3, "factory verify t --session s"),
    result(3, '{"evidence": [{"check": "bug-repro", "result": "fail"}], "phase": "parked"}'),
    {"type": "result", "result": "The run is parked.", "num_turns": 4, "total_cost_usd": 0.5,
     "duration_ms": 2000},
]


def test_factory_trial_facts(tmp_path):
    row = forensics.trial_row(make_trial(tmp_path, "factory", FACTORY_EVENTS, 0.0, 1.0))
    assert (row["lane"], row["test_after_last_edit"], row["parked_in_output"],
            row["inplace_patch_failed"], row["verify_checks"], row["failure_class"]) == (
        "fast", True, True, True, {"bug-repro:fail": 1}, None)


def test_test_before_edit_in_one_command_is_untested(tmp_path):
    events = [bash(1, "go test ./... ; sed -i 's/a/b/' a.go"), result(1, "ok"),
              {"type": "result", "result": "done", "num_turns": 1}]
    row = forensics.trial_row(make_trial(tmp_path, "baseline", events, 0.0, 0.0))
    assert row["failure_class"] == "untested_final_edit"


def test_temp_file_write_is_not_an_edit():
    call = {"name": "Bash", "input": {"command": "factory verify t > /tmp/v.json"}}
    assert "edit" not in forensics.classify(call)


def test_factory_subcommand_keeps_groups_and_drops_ids():
    found = [forensics.factory_subcommand(m) for m in
             forensics.FACTORY_RE.finditer("factory run show t; factory verify my-ticket")]
    assert found == ["run show", "verify"]


def test_test_words_inside_a_heredoc_are_not_a_test_run():
    call = {"name": "Bash", "input": {"command": "cat > t_test.py <<'EOF'\nimport pytest\nEOF\nls"}}
    assert forensics.classify(call) == {"edit"}
