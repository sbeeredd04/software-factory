"""setup, doctor, repair and uninstall (ARCHITECTURE.md AD-5, AD-11; R2, R15)."""

from __future__ import annotations

import hashlib
import json
import tomllib
from pathlib import Path

import pytest
from conftest import PLUGIN, REPO

from factory_cli import setup as setup_mod
from factory_cli.common import Context

VERSION = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["version"]
DEFAULTS = tomllib.loads((PLUGIN / "defaults.toml").read_text())
CLEAN_ROOT = REPO / "tests" / "fixtures" / "plugins" / "clean"
USER_SETTINGS = {
    "model": "opus",
    "permissions": {"allow": ["Bash(make test)", "Bash(git status *)"], "ask": ["Bash(npm *)"]},
    "enabledPlugins": {"other@market": True, "x@y": False},
    "hooks": {"Stop": []},
}


def tree(root: Path) -> dict[str, str]:
    """Relative path -> sha256 for every file under root, .git excluded."""
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*")) if p.is_file() and ".git" not in p.relative_to(root).parts
    }


def dirs(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_dir() and ".git" not in p.parts}


def settings(project: Path) -> dict:
    return json.loads((project / ".claude" / "settings.json").read_text())


def write_user_settings(project: Path, doc: dict = USER_SETTINGS, indent: int | str = 2) -> bytes:
    path = project / ".claude" / "settings.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(doc, indent=indent) + "\n")
    return path.read_bytes()


def ok(cli, project: Path, *args: str) -> dict:
    code, data, raw = cli(project, *args)
    assert code == 0, raw
    return data


def codes(result: dict) -> list[tuple[str, str]]:
    return sorted((fault["code"], fault["path"]) for fault in result["faults"])


@pytest.fixture(autouse=True)
def fake_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """HOME points at an empty sentinel; no command may write user-level files."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    yield home
    assert list(home.rglob("*")) == []


# ---- setup ---------------------------------------------------------------------


def test_fresh_setup_creates_state_and_settings(cli, project: Path) -> None:
    out = ok(cli, project, "setup")
    state = project / ".factory"
    for name in ("intent", "tickets", "runs", "cache"):
        assert (state / name).is_dir()
    assert (state / "intent" / "log.jsonl").read_bytes() == b""
    assert (state / ".gitignore").read_text().splitlines() == ["runs/", "cache/", "autopilot/", "queue/"]
    overrides = (state / "overrides.toml").read_text()
    assert tomllib.loads(overrides) == {} and overrides.startswith("#")
    assert ".claude/settings.json" in out["created"] and ".factory/installed.json" in out["created"]
    installed = json.loads((state / "installed.json").read_text())
    assert installed["schema"] == 1 and installed["core_version"] == VERSION
    doc = settings(project)
    assert doc["permissions"]["allow"] == DEFAULTS["permissions"]["allow"]
    assert doc["permissions"]["deny"] == DEFAULTS["permissions"]["deny"]
    assert doc["extraKnownMarketplaces"] == {
        "software-factory": {"source": {"source": "github", "repo": "sbeeredd04/software-factory"}}
    }
    assert doc["enabledPlugins"] == {"factory@software-factory": True}
    assert "defaultMode" not in json.dumps(doc) and "autoMode" not in json.dumps(doc)
    assert installed["settings_added"]["allow"] == doc["permissions"]["allow"]
    assert out["merged"]["enabledPlugins"] == {"factory@software-factory": True}


def test_fresh_project_is_healthy_after_setup(cli, project: Path) -> None:
    ok(cli, project, "setup")
    result = ok(cli, project, "doctor")
    assert result["healthy"] is True and result["faults"] == []


def test_setup_is_idempotent_and_byte_identical(cli, project: Path) -> None:
    ok(cli, project, "setup")
    before = tree(project)
    out = ok(cli, project, "setup")
    assert out["created"] == []
    assert out["merged"] == {"allow": [], "deny": [], "extraKnownMarketplaces": {}, "enabledPlugins": {}}
    assert tree(project) == before


def test_marketplace_repo_flag(cli, project: Path) -> None:
    ok(cli, project, "setup", "--marketplace-repo", "example/fork")
    source = settings(project)["extraKnownMarketplaces"]["software-factory"]["source"]
    assert source == {"source": "github", "repo": "example/fork"}


def test_check_commands_become_bash_allows(cli, project: Path) -> None:
    (project / ".factory").mkdir()
    (project / ".factory" / "overrides.toml").write_text(
        '[checks]\ntest = ["python3 -m pytest -q"]\nlint = ["ruff check ."]\n'
    )
    ok(cli, project, "setup")
    allow = settings(project)["permissions"]["allow"]
    assert allow[-2:] == ["Bash(python3 -m pytest -q)", "Bash(ruff check .)"]


def test_string_check_command_is_one_rule(cli, project: Path) -> None:
    (project / ".factory").mkdir()
    (project / ".factory" / "overrides.toml").write_text('[checks]\ntest = "make test"\n')
    ok(cli, project, "setup")
    assert settings(project)["permissions"]["allow"][-1] == "Bash(make test)"
    assert "Bash(m)" not in settings(project)["permissions"]["allow"]


def test_non_string_check_command_refused(cli, project: Path) -> None:
    (project / ".factory").mkdir()
    (project / ".factory" / "overrides.toml").write_text("[checks]\ntest = [1]\n")
    before = tree(project)
    code, data, _ = cli(project, "setup")
    assert code == 1 and data["error"]["code"] == "corrupt_config"
    assert tree(project) == before


def test_existing_overrides_never_rewritten(cli, project: Path) -> None:
    path = project / ".factory" / "overrides.toml"
    path.parent.mkdir()
    path.write_bytes(b"# mine\n[run]\nmax_attempts = 5\n")
    ok(cli, project, "setup")
    assert path.read_bytes() == b"# mine\n[run]\nmax_attempts = 5\n"


def test_project_settings_preserved_except_added(cli, project: Path) -> None:
    write_user_settings(project)
    out = ok(cli, project, "setup")
    doc = settings(project)
    assert list(doc) == ["model", "permissions", "enabledPlugins", "hooks", "extraKnownMarketplaces"]
    assert doc["model"] == "opus" and doc["hooks"] == {"Stop": []}
    assert doc["permissions"]["ask"] == ["Bash(npm *)"]
    assert doc["permissions"]["allow"][:2] == ["Bash(make test)", "Bash(git status *)"]
    assert doc["enabledPlugins"] == {"other@market": True, "x@y": False, "factory@software-factory": True}
    assert "Bash(git status *)" not in out["merged"]["allow"]
    added = json.loads((project / ".factory" / "installed.json").read_text())["settings_added"]
    assert "Bash(git status *)" not in added["allow"] and "Bash(make test)" not in added["allow"]
    assert added["created"] == ["permissions.deny", "extraKnownMarketplaces"]


def test_existing_marketplace_entry_not_overwritten(cli, project: Path) -> None:
    custom = {"source": {"source": "github", "repo": "someone/else"}}
    write_user_settings(project, {"extraKnownMarketplaces": {"software-factory": custom}})
    out = ok(cli, project, "setup")
    assert settings(project)["extraKnownMarketplaces"]["software-factory"] == custom
    assert out["merged"]["extraKnownMarketplaces"] == {}


@pytest.mark.parametrize("bad", [b"{not json", b"[1, 2]", b'{"permissions": []}'])
def test_corrupt_settings_refused_state_unchanged(cli, project: Path, bad: bytes) -> None:
    path = project / ".claude" / "settings.json"
    path.parent.mkdir()
    path.write_bytes(bad)
    before, before_dirs = tree(project), dirs(project)
    code, data, _ = cli(project, "setup")
    assert code == 1 and data["error"]["code"] == "corrupt_config"
    assert tree(project) == before and dirs(project) == before_dirs


def test_corrupt_overrides_refused_state_unchanged(cli, project: Path) -> None:
    path = project / ".factory" / "overrides.toml"
    path.parent.mkdir()
    path.write_bytes(b"[run\nbroken =")
    before, before_dirs = tree(project), dirs(project)
    code, data, _ = cli(project, "setup")
    assert code == 1 and data["error"]["code"] == "corrupt_config"
    assert tree(project) == before and dirs(project) == before_dirs


# ---- doctor --------------------------------------------------------------------


def test_doctor_before_setup_lists_missing_files(cli, project: Path) -> None:
    result = ok(cli, project, "doctor")
    assert result["healthy"] is False
    missing = {path for code, path in codes(result) if code == "missing_file"}
    assert {".factory/overrides.toml", ".factory/installed.json", ".factory/intent/log.jsonl",
            ".factory/runs", ".claude/settings.json"} <= missing


def test_doctor_recommendations_are_user_level_advice(cli, project: Path) -> None:
    recs = " ".join(ok(cli, project, "doctor")["recommendations"])
    assert "~/.claude/settings.json" in recs and "autoMode" in recs and "defaultMode" in recs


SEEDS = {
    "missing_file": lambda p: (p / ".factory" / "intent" / "log.jsonl").unlink(),
    "edited_render": lambda p: (p / ".factory" / "intent" / "INTENT.md").write_text("# edited\n"),
    "version_mismatch": lambda p: _set_version(p, "0.0.0-old"),
    "corrupt_config": lambda p: (p / ".factory" / "overrides.toml").write_text("[[x\n"),
    "unknown_key": lambda p: (p / ".factory" / "overrides.toml").write_text("[run]\nnope = 1\n"),
}


def _set_version(project: Path, version: str) -> None:
    path = project / ".factory" / "installed.json"
    doc = json.loads(path.read_text())
    doc["core_version"] = version
    path.write_text(json.dumps(doc))


@pytest.mark.parametrize("code", sorted(SEEDS))
def test_each_seeded_fault_is_named(cli, project: Path, code: str) -> None:
    ok(cli, project, "setup")
    SEEDS[code](project)
    result = ok(cli, project, "doctor")
    assert result["healthy"] is False
    assert [fault["code"] for fault in result["faults"]] == [code]
    assert set(result["faults"][0]) == {"code", "path", "message", "repair"}


@pytest.mark.parametrize("options", [(), ("--portable",)])
def test_doctor_reports_several_faults_together(cli, project: Path, options) -> None:
    ok(cli, project, "setup", *options)
    for code in ("missing_file", "edited_render", "version_mismatch", "unknown_key"):
        SEEDS[code](project)
    faults = ok(cli, project, "doctor")["faults"]
    assert {fault["code"] for fault in faults} == {"missing_file", "edited_render", "version_mismatch", "unknown_key"}
    assert all("setup --portable" not in fault["message"] for fault in faults)


@pytest.mark.parametrize(("portable", "recorded"), [(True, "0.1.0"), (False, "99.0.0")])
def test_return_with_a_different_cli_preserves_the_version_choice(cli, project, monkeypatch, portable, recorded):
    ctx = Context(project=project, plugin_root=PLUGIN)
    monkeypatch.setattr(setup_mod, "_core_version", lambda _: recorded)
    setup_mod._install(ctx, setup_mod.DEFAULT_REPO, portable=portable)
    before = tree(project)
    assignment = ok(cli, project, "assignment")
    doctor = ok(cli, project, "doctor")
    assert tree(project) == before
    code, result, _ = cli(project, "begin", "returning", "--session", "one", "--ask", "Resume work")
    assert tree(project)[".factory/installed.json"] == before[".factory/installed.json"]
    assert assignment["runtime"] == "degraded" and assignment["faults"] == ["version_mismatch"]
    assert code == 1 and result["error"]["code"] == "unhealthy"
    refusal = result["error"]["message"]
    assert "sstack doctor" in refusal and "factory:setup" not in refusal
    assert "sstack doctor" in assignment["notice"]
    fault, = doctor["faults"]
    message = fault["message"]
    assert recorded in message and VERSION in message and "trusted" in message
    assert ("setup --portable" in message) == portable
    assert ("Claude" in message) != portable
    assert fault["repair"] and not doctor["healthy"]


def test_pending_settings_belong_to_the_version_that_prepared_them(cli, project, monkeypatch):
    from test_setup_protected_settings import blocked_setup

    blocked_setup(cli, project)
    before = tree(project)
    matched = ok(cli, project, "doctor")
    assert any(f["code"] == "settings_pending" and "factory setup" in f["message"] for f in matched["faults"])
    ctx = Context(project=project, plugin_root=PLUGIN)
    monkeypatch.setattr(setup_mod, "_core_version", lambda _: "99.0.0")
    faults = {item["code"]: item for item in setup_mod.diagnose(ctx)["faults"]}
    assert "version_mismatch" in faults and "settings_pending" in faults
    assert "factory setup" not in faults["settings_pending"]["message"]
    assert "Edit or Write" not in faults["settings_pending"]["message"]
    assert tree(project) == before


def test_doctor_does_not_write(cli, project: Path) -> None:
    ok(cli, project, "setup")
    SEEDS["edited_render"](project)
    SEEDS["version_mismatch"](project)
    before = tree(project)
    ok(cli, project, "doctor")
    assert tree(project) == before


def test_missing_dependency_from_module_check(cli, project: Path) -> None:
    ok(cli, project, "setup")
    root = REPO / "tests" / "fixtures" / "plugins" / "missing-dep"
    result = ok(cli, project, "doctor", "--modules-root", str(root))
    assert {fault["code"] for fault in result["faults"]} == {"missing_dependency"}
    assert ok(cli, project, "doctor", "--modules-root", str(CLEAN_ROOT))["healthy"] is True


def test_python_version_fault(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ctx = Context(project=project, plugin_root=PLUGIN)
    setup_mod._install(ctx, setup_mod.DEFAULT_REPO)
    monkeypatch.setattr(setup_mod, "_python_version", lambda: (3, 10))
    result = setup_mod.diagnose(ctx)
    assert [fault["code"] for fault in result["faults"]] == ["python_version"]


def test_corrupt_settings_and_installed_reported(cli, project: Path) -> None:
    ok(cli, project, "setup")
    (project / ".claude" / "settings.json").write_text("{oops")
    (project / ".factory" / "installed.json").write_text("{oops")
    assert codes(ok(cli, project, "doctor")) == [
        ("corrupt_config", ".claude/settings.json"), ("corrupt_config", ".factory/installed.json"),
    ]


# ---- repair --------------------------------------------------------------------


@pytest.mark.parametrize("code", ["missing_file", "edited_render", "version_mismatch"])
def test_repair_heals_each(cli, project: Path, code: str) -> None:
    ok(cli, project, "setup")
    healthy = tree(project)
    SEEDS[code](project)
    out = ok(cli, project, "repair")
    assert [fault["code"] for fault in out["repaired"]] == [code] and out["remaining"] == []
    assert ok(cli, project, "doctor")["healthy"] is True
    if code != "edited_render":
        assert tree(project) == healthy


def test_repair_heals_several_and_restores_settings(cli, project: Path) -> None:
    ok(cli, project, "setup")
    healthy = tree(project)
    for code in ("missing_file", "version_mismatch"):
        SEEDS[code](project)
    (project / ".factory" / "cache").rmdir()
    (project / ".claude" / "settings.json").unlink()
    out = ok(cli, project, "repair")
    assert out["remaining"] == [] and len(out["repaired"]) == 4
    assert tree(project) == healthy


def test_repair_readds_removed_entries(cli, project: Path) -> None:
    ok(cli, project, "setup")
    installed = (project / ".factory" / "installed.json").read_bytes()
    doc = settings(project)
    doc["permissions"]["deny"].remove("Bash(codex *)")
    (project / ".claude" / "settings.json").write_text(json.dumps(doc, indent=2) + "\n")
    ok(cli, project, "repair")
    assert sorted(settings(project)["permissions"]["deny"]) == sorted(DEFAULTS["permissions"]["deny"])
    record = json.loads((project / ".factory" / "installed.json").read_text())["settings_added"]
    assert sorted(record["deny"]) == sorted(json.loads(installed)["settings_added"]["deny"])


def test_repair_reports_corrupt_overrides_without_overwriting(cli, project: Path) -> None:
    ok(cli, project, "setup")
    SEEDS["corrupt_config"](project)
    SEEDS["version_mismatch"](project)
    before = (project / ".factory" / "overrides.toml").read_bytes()
    settings_before = (project / ".claude" / "settings.json").read_bytes()
    out = ok(cli, project, "repair")
    assert [fault["code"] for fault in out["remaining"]] == ["corrupt_config"]
    assert [fault["code"] for fault in out["repaired"]] == ["version_mismatch"]
    assert (project / ".factory" / "overrides.toml").read_bytes() == before
    assert (project / ".claude" / "settings.json").read_bytes() == settings_before


def test_repair_leaves_unknown_key_in_place(cli, project: Path) -> None:
    ok(cli, project, "setup")
    SEEDS["unknown_key"](project)
    out = ok(cli, project, "repair")
    assert [fault["code"] for fault in out["remaining"]] == ["unknown_key"]
    assert (project / ".factory" / "overrides.toml").read_text() == "[run]\nnope = 1\n"


# ---- uninstall -----------------------------------------------------------------


@pytest.mark.parametrize("indent", [2, 4, "\t"])
def test_uninstall_restores_project_settings_byte_for_byte(cli, project: Path, indent: int | str) -> None:
    original = write_user_settings(project, indent=indent)
    ok(cli, project, "setup")
    state = {k: v for k, v in tree(project).items() if k.startswith(".factory/")}
    out = ok(cli, project, "uninstall")
    assert (project / ".claude" / "settings.json").read_bytes() == original
    assert {k: v for k, v in tree(project).items() if k.startswith(".factory/")} == state
    assert out["removed"]["enabledPlugins"] == {"factory@software-factory": True}
    assert "Bash(git status *)" not in out["removed"]["allow"]


def test_uninstall_removes_settings_file_it_created(cli, project: Path) -> None:
    ok(cli, project, "setup")
    state = tree(project)
    ok(cli, project, "uninstall")
    assert not (project / ".claude").exists()
    expected = {k: v for k, v in state.items() if k.startswith(".factory/")}
    assert tree(project) == {"README.md": state["README.md"], **expected}


def test_uninstall_keeps_entries_user_changed_and_added(cli, project: Path) -> None:
    ok(cli, project, "setup")
    doc = settings(project)
    doc["enabledPlugins"]["factory@software-factory"] = False
    doc["permissions"]["allow"].append("Bash(make lint)")
    doc["env"] = {"A": "1"}
    (project / ".claude" / "settings.json").write_text(json.dumps(doc, indent=2) + "\n")
    ok(cli, project, "uninstall")
    assert settings(project) == {
        "permissions": {"allow": ["Bash(make lint)"]},
        "enabledPlugins": {"factory@software-factory": False},
        "env": {"A": "1"},
    }


def test_uninstall_without_setup_is_refused(cli, project: Path) -> None:
    before = tree(project)
    code, data, _ = cli(project, "uninstall")
    assert code == 1 and data["error"]["code"] == "not_installed"
    assert tree(project) == before


def test_rules_user_adds_after_uninstall_survive_next_uninstall(cli, project: Path) -> None:
    original = write_user_settings(project, {"model": "x"})
    ok(cli, project, "setup")
    ok(cli, project, "uninstall")
    assert (project / ".claude" / "settings.json").read_bytes() == original
    mine = {"model": "x", "permissions": {"allow": ["Bash(git status *)"]}, "enabledPlugins": {"a@b": True}}
    write_user_settings(project, mine)
    ok(cli, project, "setup")
    ok(cli, project, "uninstall")
    assert settings(project) == mine


def test_doctor_reports_removed_deny_rule_and_repair_restores_it(project, cli):
    import json as _json
    assert cli(project, "setup")[0] == 0
    path = project / ".claude" / "settings.json"
    doc = _json.loads(path.read_text())
    doc["permissions"]["deny"].remove("Bash(git push --force *)")
    path.write_text(_json.dumps(doc, indent=2) + "\n")
    code, out, _ = cli(project, "doctor")
    assert out["healthy"] is False
    assert any(f["code"] == "settings_drift" and "git push --force" in f["message"] for f in out["faults"])
    cli(project, "repair")
    assert cli(project, "doctor")[1]["healthy"] is True


def test_default_allow_lets_audit_chunk_agents_run_factory_and_write_drafts():
    """Subagents may not get a skill's allowed-tools, so the settings allow list carries both.
    An Edit(path) rule covers Write too; a bare Write would pre-approve every file."""
    allow = DEFAULTS["permissions"]["allow"]
    assert {"Bash(factory *)", "Edit(/.factory/audit/drafts/**)"} <= set(allow) and "Write" not in allow
