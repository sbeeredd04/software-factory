"""factory stop: turn control after the background-task rule (DE1, AUTOPILOT-DESIGN 5)."""

from __future__ import annotations

import json
from pathlib import Path

from conftest import git
from test_lean import SESSION, TICKET, begin, setup_committed

QUESTION = {"last_assistant_message": "Done with step one.\n\nShould I use the new parser?"}


def stop(cli, project: Path, event: dict | None = None, env: dict | None = None):
    code, data, _ = cli(project, "stop", stdin=json.dumps({"session_id": "cc-1", **(event or {})}), env=env)
    assert code == 0, data
    return data


def override(project: Path, text: str) -> None:
    path = project / ".factory" / "overrides.toml"
    path.write_text(path.read_text(encoding="utf-8") + "\n" + text + "\n", encoding="utf-8")


def test_background_tasks_still_block_first(cli, project):
    data = stop(cli, project, {"background_tasks": [{"id": "bash-1"}]})
    assert data["decision"] == "block"
    assert "Background tasks" in data["reason"]


def test_an_unconfigured_project_allows_the_stop(cli, project):
    assert stop(cli, project, QUESTION) is None


def test_a_claimed_build_run_blocks_and_names_the_run(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project)[0] == 0
    data = stop(cli, project)
    assert data["decision"] == "block"
    assert TICKET in data["reason"] and "build" in data["reason"]


def test_stop_hook_active_without_progress_allows_the_stop(cli, project):
    setup_committed(cli, project)
    begin(cli, project)
    assert stop(cli, project)["decision"] == "block"
    assert stop(cli, project, {"stop_hook_active": True}) is None


def test_stop_hook_active_after_progress_blocks_again(cli, project):
    setup_committed(cli, project)
    begin(cli, project)
    assert stop(cli, project)["decision"] == "block"
    (project / "work.txt").write_text("progress\n", encoding="utf-8")
    assert stop(cli, project, {"stop_hook_active": True})["decision"] == "block"


def test_every_chained_block_needs_fresh_progress(cli, project):
    setup_committed(cli, project)
    begin(cli, project)
    for n in range(10):  # past the platform cap of 8: each block follows progress, so none is spent idle
        (project / "work.txt").write_text(f"{n}\n", encoding="utf-8")
        assert stop(cli, project, {"stop_hook_active": n > 0}) is not None
    assert stop(cli, project, {"stop_hook_active": True}) is None


def test_progress_in_a_lane_worktree_counts(cli, project):
    setup_committed(cli, project)
    begin(cli, project)
    lane = project.parent / "lane-x"
    git(project, "worktree", "add", "-q", "-b", "side", str(lane))
    assert stop(cli, project)["decision"] == "block"
    (lane / "edit.txt").write_text("lane work\n", encoding="utf-8")
    assert stop(cli, project, {"stop_hook_active": True})["decision"] == "block"
    assert stop(cli, project, {"stop_hook_active": True}) is None


def test_a_question_ending_at_low_tier_blocks_with_an_assumption(cli, project):
    setup_committed(cli, project)
    begin(cli, project)
    data = stop(cli, project, QUESTION)
    assert data["decision"] == "block"
    assert "factory assume" in data["reason"]


def test_a_question_ending_at_high_tier_allows_the_stop(cli, project):
    setup_committed(cli, project)
    assert begin(cli, project, "--lane", "high")[1]["phase"] == "plan"
    assert stop(cli, project, QUESTION) is None


def test_the_flag_off_turns_question_blocking_off(cli, project):
    setup_committed(cli, project)
    override(project, "[autopilot]\nblock_questions = false")
    begin(cli, project)
    data = stop(cli, project, QUESTION)
    assert "factory assume" not in data["reason"]  # the build rule still holds


def test_the_flag_off_keeps_the_build_rule_at_high_tier(cli, project):
    setup_committed(cli, project)
    override(project, "[autopilot]\nblock_questions = false")
    begin(cli, project, "--lane", "high")
    path = project / ".factory" / "runs" / f"{TICKET}.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**record, "phase": "build"}), encoding="utf-8")  # as if the plan was approved
    data = stop(cli, project, QUESTION)
    assert data is not None and "build" in data["reason"], data


def test_assume_records_the_assumption_on_the_run(cli, project):
    setup_committed(cli, project)
    begin(cli, project)
    code, data, _ = cli(project, "assume", TICKET, "--session", SESSION, "--text", "Use the new parser.")
    assert code == 0, data
    assert data["assumptions"] == ["Use the new parser."]
    code, refused, _ = cli(project, "assume", TICKET, "--session", "other", "--text", "x")
    assert code == 1, refused


def test_unattended_with_a_workable_backlog_ticket_blocks(cli, project):
    setup_committed(cli, project)
    (project / "backlog").mkdir()
    (project / "backlog" / "b1.md").write_text("---\nid: b1\ntitle: Fix the date parser\n---\nIt drops the year.\n",
                                               encoding="utf-8")
    env = {"FACTORY_UNATTENDED": "1"}
    data = stop(cli, project, env=env)
    assert data["decision"] == "block" and "b1" in data["reason"]
    assert stop(cli, project) is None  # attended: open backlog does not hold the turn


def test_a_broken_state_file_allows_the_stop(cli, project):
    setup_committed(cli, project)
    begin(cli, project)
    cache = project / ".factory" / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    (cache / "stop.json").write_text("{not json", encoding="utf-8")
    assert stop(cli, project) is None
