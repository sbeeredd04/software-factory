"""Setup safety: additive permission overrides, no user-level writes, old Python, internal
errors as JSON (ARCHITECTURE.md AD-4, AD-11)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from factory_cli import cli as kernel
from test_setup import DEFAULTS, ok, settings

SHIPPED = DEFAULTS["permissions"]


@pytest.fixture(autouse=True)
def fake_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    return home


def overrides(project: Path, text: str) -> None:
    (project / ".factory").mkdir(exist_ok=True)
    (project / ".factory" / "overrides.toml").write_text(text, encoding="utf-8")


# ---------- permissions: overrides add, never remove ----------

def test_empty_deny_override_keeps_every_shipped_deny(cli, project):
    overrides(project, '[permissions]\ndeny = []\nallow = ["Bash(make docs)"]\n')
    ok(cli, project, "setup")
    perms = settings(project)["permissions"]
    assert all(rule in perms["deny"] for rule in SHIPPED["deny"])
    assert all(rule in perms["allow"] for rule in SHIPPED["allow"])
    assert "Bash(make docs)" in perms["allow"]


@pytest.mark.parametrize("rule", ["Bash(*)", "Bash", "*", "Bash( * )", "Bash(:*)"])
def test_broad_allow_override_refused(cli, project, rule):
    overrides(project, f'[permissions]\ndeny = []\nallow = ["{rule}"]\n')
    code, data, _ = cli(project, "setup")
    assert code == 1 and data["error"]["code"] == "unsafe_permission"
    assert not (project / ".claude").exists()
    assert not (project / ".factory" / "installed.json").exists()


def test_broad_check_command_refused(cli, project):
    overrides(project, '[checks]\ntest = ["*"]\n')
    code, data, _ = cli(project, "setup")
    assert code == 1 and data["error"]["code"] == "unsafe_permission"


def test_extra_deny_rules_are_added(cli, project):
    overrides(project, '[permissions]\ndeny = ["Bash(curl *)"]\n')
    ok(cli, project, "setup")
    deny = settings(project)["permissions"]["deny"]
    assert "Bash(curl *)" in deny and all(rule in deny for rule in SHIPPED["deny"])


def test_doctor_reports_unsafe_overrides(cli, project):
    ok(cli, project, "setup")
    overrides(project, '[permissions]\nallow = ["Bash(*)"]\n[guard]\nrm_outside_repo = false\n')
    data = ok(cli, project, "doctor")
    unsafe = [f for f in data["faults"] if f["code"] == "unsafe_override"]
    assert len(unsafe) == 2 and not any(f["repair"] for f in unsafe)
    assert data["healthy"] is False


def test_repair_skips_settings_merge_with_broad_allow(cli, project):
    ok(cli, project, "setup")
    before = (project / ".claude" / "settings.json").read_bytes()
    overrides(project, '[permissions]\nallow = ["Bash(*)"]\n')
    data = ok(cli, project, "repair")
    assert any(f["code"] == "unsafe_override" for f in data["remaining"])
    assert (project / ".claude" / "settings.json").read_bytes() == before


# ---------- never the user-level settings file ----------

@pytest.mark.parametrize("command", ["setup", "repair", "uninstall"])
def test_project_at_home_refused(cli, fake_home, command):
    code, data, _ = cli(fake_home, command)
    assert code == 1 and data["error"]["code"] == "user_settings"
    assert list(fake_home.rglob("*")) == []


# ---------- old Python ----------

OLD = {"FACTORY_FAKE_PYTHON": "3.10"}


def test_old_python_doctor_reports_fault(cli, project):
    code, data, _ = cli(project, "doctor", env=OLD)
    assert code == 0 and data["healthy"] is False
    assert [f["code"] for f in data["faults"]] == ["python_version"]


def test_old_python_status_says_so(cli, project):
    code, data, _ = cli(project, "status", env=OLD)
    assert code == 0 and "3.10" in data["line"]


def test_old_python_setup_refused(cli, project):
    code, data, _ = cli(project, "setup", env=OLD)
    assert code == 1 and data["error"]["code"] == "python_version"
    assert not (project / ".factory").exists()


def test_old_python_guard_silent(cli, project):
    code, data, raw = cli(project, "guard", stdin='{"tool_name": "Bash"}', env=OLD)
    assert code == 0 and raw == ""


# ---------- internal errors stay JSON ----------

def test_os_error_reported_as_internal(cli, project):
    (project / ".factory").mkdir()
    (project / ".factory" / "intent").write_text("not a directory", encoding="utf-8")
    code, data, _ = cli(project, "intent", "append", "--type", "note", "--text", "x")
    assert code == 1 and data["error"]["code"] == "internal"


@pytest.mark.parametrize("error", [RuntimeError("generator raised StopIteration"), AttributeError("x"), IndexError("x"),
                                   subprocess.CalledProcessError(1, ["git"])], ids=lambda error: type(error).__name__)
def test_any_python_error_is_reported_as_internal_and_never_as_a_traceback(monkeypatch, capsys, error):
    def broken(_project, *, session_fallback):
        assert session_fallback is (command != "readiness")
        raise error

    monkeypatch.setattr(kernel, "resolve_project", broken)
    for command in ("status", "readiness"):
        assert kernel.main([command]) == 1
        output = capsys.readouterr()
        assert "Traceback" not in output.err
        said = json.loads(output.out)["error"]
        assert said["code"] == "internal" and type(error).__name__ in said["message"]


# ---------- the session marks stay out of git ----------

def ignored(project: Path, rel: str) -> bool:
    import subprocess
    return subprocess.run(["git", "check-ignore", "-q", rel], cwd=project).returncode == 0


def test_setup_keeps_the_session_marks_out_of_git(cli, project):
    ok(cli, project, "setup")
    assert ignored(project, ".factory/autopilot/sessions.json")


def test_setup_adds_missing_ignore_lines_to_an_older_install(cli, project):
    (project / ".factory").mkdir()
    (project / ".factory" / ".gitignore").write_text("runs/*.lock\ncache/\nmine/\n", encoding="utf-8")
    ok(cli, project, "setup")
    assert ignored(project, ".factory/autopilot/sessions.json")
    assert (project / ".factory" / ".gitignore").read_text().splitlines()[:3] == ["runs/*.lock", "cache/", "mine/"]
