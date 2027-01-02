"""SessionStart status line (ARCHITECTURE.md AD-12): one line, never a hard failure."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from factory_cli import project as project_mod
from factory_cli.common import Context, dumps
from factory_cli.project import RULINGS, SAY_BACK, SECOND_LOOK
from conftest import PLUGIN


def set_up(root: Path) -> Path:
    state = root / ".factory"
    (state / "runs").mkdir(parents=True)
    (state / "intent").mkdir()
    (state / "installed.json").write_text(
        dumps({"schema": 1, "core_version": "0.1.0", "settings_added": {}}), encoding="utf-8",
    )
    return state


def add_run(state: Path, ticket: str, phase: str, question: str | None = None) -> None:
    record = {"schema": 1, "ticket": ticket, "phase": phase, "question": question}
    (state / "runs" / f"{ticket}.json").write_text(dumps(record), encoding="utf-8")


def test_empty_project_says_not_set_up(project, cli):
    code, data, _ = cli(project, "status")
    assert code == 0
    assert "not set up" in data["line"]
    assert "factory:setup" in data["line"]


def test_populated_project_summarises(project, cli):
    state = set_up(project)
    entries = [{"id": f"I{n}", "type": "note", "text": "t"} for n in (1, 2, 3)]
    (state / "intent" / "log.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in entries), encoding="utf-8",
    )
    add_run(state, "T1", "build")
    add_run(state, "T2", "build")
    add_run(state, "T3", "parked", question="Which API?")
    add_run(state, "T4", "done")
    add_run(state, "T5", "closed")
    code, data, _ = cli(project, "status")
    assert code == 0
    assert data["line"] == (
        f"Factory 0.1.0: set up; intent v3; runs: build 2, parked 1; parked questions: 1. {SAY_BACK} {SECOND_LOOK} {RULINGS} "
        "Read .factory/intent/INTENT.md before changing behaviour."
    )


def test_a_person_who_asks_gets_the_state_without_the_instructions(project, cli):
    """The line has grown to a paragraph of instructions, and an agent showed all of it to somebody who asked what was left."""
    state = set_up(project)
    add_run(state, "T1", "build")
    _, data, _ = cli(project, "status")
    assert data["state"] == "Factory 0.1.0: set up; intent v0; runs: build 1; parked questions: 0."
    assert data["line"].startswith(data["state"])
    shown = (PLUGIN / "skills" / "start" / "references" / "status.md").read_text(encoding="utf-8")
    assert "show its `state` as it is" in shown


def test_set_up_without_runs_or_intent(project, cli):
    set_up(project)
    _, data, _ = cli(project, "status")
    assert data["line"] == (
        f"Factory 0.1.0: set up; intent v0; runs: no active runs; parked questions: 0. {SAY_BACK} {RULINGS}"
    )


def test_read_intent_hint_is_last_even_after_unreadable_note(project, cli):
    state = set_up(project)
    (state / "intent" / "log.jsonl").write_text('{"id": "I1", "type": "note", "text": "t"}\n', encoding="utf-8")
    (state / "runs" / "T9.json").write_text("not json", encoding="utf-8")
    _, data, _ = cli(project, "status")
    assert data["line"].endswith(
        f"1 unreadable run records; run factory doctor. {SAY_BACK} {SECOND_LOOK} {RULINGS} Read .factory/intent/INTENT.md before changing behaviour."
    )


def test_no_read_intent_hint_at_intent_v0(project, cli):
    set_up(project)
    _, data, _ = cli(project, "status")
    assert "INTENT.md" not in data["line"]


def test_status_is_single_line(project, cli):
    state = set_up(project)
    add_run(state, "T1", "verify")
    _, data, _ = cli(project, "status")
    assert "\n" not in data["line"]


def test_corrupt_installed_degrades_to_not_set_up(project, cli):
    state = project / ".factory"
    state.mkdir()
    (state / "installed.json").write_text("{broken", encoding="utf-8")
    code, data, _ = cli(project, "status")
    assert code == 0
    assert "not set up" in data["line"]


def test_corrupt_run_record_is_counted_not_fatal(project, cli):
    state = set_up(project)
    add_run(state, "T1", "build")
    (state / "runs" / "T9.json").write_text("not json", encoding="utf-8")
    (state / "runs" / "T8.json").write_text('{"phase": 3}', encoding="utf-8")
    code, data, _ = cli(project, "status")
    assert code == 0
    assert data["line"] == (
        "Factory 0.1.0: set up; intent v0; runs: build 1; parked questions: 0. "
        f"2 unreadable run records; run factory doctor. {SAY_BACK} {RULINGS}"
    )


def test_read_installed_api(project):
    ctx = Context(project=project, plugin_root=PLUGIN)
    assert project_mod.read_installed(ctx) is None
    set_up(project)
    assert project_mod.installed_path(ctx) == project / ".factory" / "installed.json"
    assert project_mod.read_installed(ctx)["core_version"] == "0.1.0"


def test_every_session_with_a_person_is_asked_to_say_the_request_back(project, cli):
    set_up(project)
    assert SAY_BACK in cli(project, "status")[1]["line"]
    assert SAY_BACK in hook_context(cli(project, "status", "--hook", env={"CLAUDE_CODE_ENTRYPOINT": "cli"})[1])


def test_the_list_goes_to_the_second_agent_once_the_record_holds_anything(project, cli):
    """A session without a command never asked it, though the README said so (H97)."""
    state = set_up(project)
    assert SECOND_LOOK not in cli(project, "status")[1]["line"]
    (state / "intent" / "log.jsonl").write_text('{"id": "I1", "type": "decision", "text": "t"}\n', encoding="utf-8")
    assert f"{SAY_BACK} {SECOND_LOOK}" in cli(project, "status")[1]["line"]
    assert SECOND_LOOK not in cli(project, "status", env={"FACTORY_UNATTENDED": "1"})[1]["line"]
    (state / "overrides.toml").write_text("[session]\nsay_back = false\n", encoding="utf-8")
    assert SECOND_LOOK not in cli(project, "status")[1]["line"]


def test_a_session_with_a_person_is_told_whose_decision_goes_on_the_record(project, cli):
    """Without it 57 of 91 entries were the agent's own picks (H98). It needs no record yet: the first ruling is one too."""
    state = set_up(project)
    line = cli(project, "status")[1]["line"]
    assert RULINGS in line and "A pick they only let stand is not theirs" in RULINGS
    assert RULINGS not in cli(project, "status", env={"FACTORY_UNATTENDED": "1"})[1]["line"]
    (state / "overrides.toml").write_text("[session]\nsay_back = false\n", encoding="utf-8")
    assert RULINGS not in cli(project, "status")[1]["line"]


def test_nobody_answers_in_an_unattended_or_a_print_run(project, cli):
    set_up(project)
    for env in ({"FACTORY_UNATTENDED": "1"}, {"CLAUDE_CODE_ENTRYPOINT": "sdk-cli"}):
        assert SAY_BACK not in cli(project, "status", env=env)[1]["line"], env


def test_a_project_can_turn_it_off_and_broken_settings_do_not(project, cli):
    overrides = set_up(project) / "overrides.toml"
    overrides.write_text("[session]\nsay_back = false\n", encoding="utf-8")
    assert SAY_BACK not in cli(project, "status")[1]["line"]
    overrides.write_text("[session\n", encoding="utf-8")
    assert SAY_BACK in cli(project, "status")[1]["line"]


def test_a_project_that_is_not_set_up_is_left_alone(project, cli):
    assert SAY_BACK not in cli(project, "status")[1]["line"]


# ---------- status --hook (SessionStart hook shape) ----------

def hook_context(data: dict) -> str:
    assert list(data) == ["hookSpecificOutput"]
    output = data["hookSpecificOutput"]
    assert output["hookEventName"] == "SessionStart"
    return output["additionalContext"]


def test_hook_wraps_the_status_line(project, cli):
    set_up(project)
    _, plain, _ = cli(project, "status")
    code, data, _ = cli(project, "status", "--hook")
    assert (code, hook_context(data)) == (0, plain["line"])


def test_hook_on_empty_project_says_not_set_up(project, cli):
    code, data, _ = cli(project, "status", "--hook")
    assert code == 0 and "not set up" in hook_context(data)


def test_hook_on_corrupt_state_exits_zero(project, cli):
    state = project / ".factory"
    state.mkdir()
    (state / "installed.json").write_text("{broken", encoding="utf-8")
    code, data, _ = cli(project, "status", "--hook")
    assert code == 0 and "not set up" in hook_context(data)


def test_hook_on_old_python_keeps_the_shape(project, cli):
    code, data, _ = cli(project, "status", "--hook", env={"FACTORY_FAKE_PYTHON": "3.10"})
    assert code == 0 and "3.10" in hook_context(data)


def _fake_python(bin_dir: Path, name: str, marker: Path) -> None:
    """A `python3.N` on PATH that records it ran, then runs the real interpreter unpinned."""
    script = bin_dir / name
    script.write_text(
        f'#!/bin/sh\necho ran > "{marker}"\nunset FACTORY_FAKE_PYTHON\nexec "{sys.executable}" "$@"\n'
    )
    script.chmod(0o755)


def test_old_python3_reruns_under_a_newer_python_on_path(project, cli, tmp_path):
    bin_dir, marker = tmp_path / "bin", tmp_path / "ran"
    bin_dir.mkdir()
    _fake_python(bin_dir, "python3.19", marker)
    path = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"
    code, data, _ = cli(project, "status", env={"FACTORY_FAKE_PYTHON": "3.9", "PATH": path})
    assert (code, marker.exists(), "older than" in json.dumps(data)) == (0, True, False)


def test_factory_python_overrides_the_path_search(project, cli, tmp_path):
    bin_dir, marker = tmp_path / "bin", tmp_path / "ran"
    bin_dir.mkdir()
    _fake_python(bin_dir, "chosen-python", marker)
    env = {"FACTORY_FAKE_PYTHON": "3.9", "FACTORY_PYTHON": str(bin_dir / "chosen-python")}
    code, _, _ = cli(project, "status", env=env)
    assert (code, marker.exists()) == (0, True)


def test_session_and_summary_use_the_same_observation(project):
    from unittest.mock import patch

    set_up(project)
    ctx = Context(project, PLUGIN)
    counts = [({"build": 1}, 0, 0), ({"parked": 1}, 1, 0)]
    with (patch.object(project_mod, "_run_counts", side_effect=counts) as runs,
          patch.object(project_mod, "_intent_version", side_effect=[1, 2]) as versions):
        for i in (1, 2):
            result = project_mod.status(ctx)
            assert result["line"].startswith(result["state"])
            assert f"intent v{i}" in result["state"] and f"parked questions: {i - 1}" in result["state"]
            assert runs.call_count == versions.call_count == i
