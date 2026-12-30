"""Unattended mode (ARCHITECTURE.md AD-12): status field, status line, config key, doctor."""

from __future__ import annotations

from pathlib import Path

from factory_cli.common import dumps

SENTENCE = ("Unattended: decide what you can undo, record it with factory assume and continue. Park only for a "
            "class-I action (factory authority show), a high-tier run or a principle conflict; for new scope, an "
            "intent mismatch or a spec contradiction, record the narrowest reading with factory assume <id> "
            "--session <s> <<'TEXT' (the words on the next line) and continue.")


def set_up(root: Path) -> None:
    state = root / ".factory"
    (state / "runs").mkdir(parents=True)
    (state / "installed.json").write_text(
        dumps({"schema": 1, "core_version": "0.1.0", "settings_added": {}}), encoding="utf-8",
    )


def status(project: Path, cli, env: dict | None = None) -> dict:
    code, data, out = cli(project, "status", env={"FACTORY_UNATTENDED": "", **(env or {})})
    assert code == 0, out
    return data


def test_default_is_attended(project, cli):
    set_up(project)
    data = status(project, cli)
    assert data["unattended"] is False and SENTENCE not in data["line"]


def test_env_turns_it_on(project, cli):
    set_up(project)
    data = status(project, cli, {"FACTORY_UNATTENDED": "1"})
    assert data["unattended"] is True and data["line"].endswith(SENTENCE)


def test_overrides_do_not_turn_it_on(project, cli):
    set_up(project)
    (project / ".factory" / "overrides.toml").write_text("[run]\nunattended = true\n")
    data = status(project, cli)
    assert data["unattended"] is False and SENTENCE not in data["line"]


def test_not_set_up_still_reports_env(project, cli):
    data = status(project, cli, {"FACTORY_UNATTENDED": "1"})
    assert data["unattended"] is True and "not set up" in data["line"]


def test_hook_line_carries_the_sentence(project, cli):
    set_up(project)
    code, data, _ = cli(project, "status", "--hook", env={"FACTORY_UNATTENDED": "1"})
    assert code == 0 and SENTENCE in data["hookSpecificOutput"]["additionalContext"]


def test_doctor_flags_the_ignored_key(project, cli):
    code, _, out = cli(project, "setup")
    assert code == 0, out
    overrides = project / ".factory" / "overrides.toml"
    overrides.write_text(overrides.read_text() + "\n[run]\nunattended = true\n")
    _, data, _ = cli(project, "doctor")
    assert [f for f in data["faults"] if f["code"] == "unknown_key" and "run.unattended" in f.get("detail", str(f))]
