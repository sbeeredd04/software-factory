"""Setup under a write-protected .claude/settings.json (the Claude Code sandbox).

The sandbox makes a shell command's writes to .claude settings files fail even inside the working
directory (Bash sandboxing reference, "Configuration files that sandboxed writes can fail on"), so
setup's rename failed with EBUSY and the whole command died as an internal error. Setup now
writes everything else and returns the settings merge for the Edit or Write tool, which run
outside the sandbox and follow permission rules; installed.json records it so doctor reports it.
FACTORY_FAULT=ebusy:<part> plants the refused rename.
"""

from __future__ import annotations

import json
from pathlib import Path

BUSY = {"FACTORY_FAULT": "ebusy:.claude/settings.json"}


def installed(project: Path) -> dict:
    return json.loads((project / ".factory" / "installed.json").read_text(encoding="utf-8"))


def blocked_setup(cli, project: Path) -> dict:
    code, data, _ = cli(project, "setup", env=BUSY)
    assert code == 0, data
    return data


def test_setup_writes_the_rest_and_returns_the_settings_merge(cli, project):
    data = blocked_setup(cli, project)
    pending = data["pending_settings"]
    assert pending["path"] == ".claude/settings.json" and pending["errno"] == "EBUSY"
    assert json.loads(pending["content"])["permissions"]["allow"] == pending["merge"]["allow"] != []
    assert not (project / ".claude" / "settings.json").exists()
    assert (project / ".factory" / "overrides.toml").is_file()


def test_installed_records_the_pending_step_and_doctor_reports_it(cli, project):
    blocked_setup(cli, project)
    assert installed(project)["pending_settings"]["path"] == ".claude/settings.json"
    assert installed(project)["settings_added"]["allow"] == []
    _, doctor, _ = cli(project, "doctor")
    assert "settings_pending" in {fault["code"] for fault in doctor["faults"]}


def test_a_merge_applied_by_hand_is_recorded_as_setups_and_uninstall_removes_it(cli, project):
    pending = blocked_setup(cli, project)["pending_settings"]
    path = project / ".claude" / "settings.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(pending["content"], encoding="utf-8")  # what the Write tool does
    code, data, _ = cli(project, "setup")
    assert code == 0 and "pending_settings" not in data, data
    assert "pending_settings" not in installed(project)
    assert installed(project)["settings_added"]["allow"] == pending["merge"]["allow"]
    _, doctor, _ = cli(project, "doctor")
    assert "settings_pending" not in {fault["code"] for fault in doctor["faults"]}
    code, data, _ = cli(project, "uninstall")
    assert code == 0 and data["removed"]["allow"] == pending["merge"]["allow"], data


def test_another_write_failure_still_fails(cli, project):
    code, data, _ = cli(project, "setup", env={"FACTORY_FAULT": "enospc:.claude/settings.json"})
    assert code != 0 and data["error"]["code"] != "usage", data
