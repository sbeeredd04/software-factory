"""Exercise the portable skill adapter in disposable projects without launching a host."""
import json
import os
import subprocess
import sys

import pytest

from conftest import REPO, git

SCRIPT = REPO / "scripts/host_pack.py"
SKILLS = {
    "factory": "start setup intake loop principles stack improve help audit",
    "factory-design": "design smell-audit refactor pattern-judgment unslop",
    "factory-ship": "check",
    "factory-bugs": "report",
}
EXPECTED = {
    "sstack" if key == "start" else f"sstack-{key}": (plugin, key)
    for plugin, keys in SKILLS.items() for key in keys.split()
}


@pytest.fixture
def target(tmp_path, monkeypatch):
    root = tmp_path / "consumer project"
    root.mkdir()
    git(root, "init", "-q")
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("CODEX_HOME", str(home / ".codex"))
    guards = tmp_path / "guards"
    guards.mkdir()
    for name in ("claude", "codex", "cursor", "cursor-agent"):
        guard = guards / name
        guard.write_text('#!/bin/sh\necho "$0" >> "$HOME/host-called"\nexit 99\n')
        guard.chmod(0o755)
    monkeypatch.setenv("PATH", str(guards) + os.pathsep + os.environ["PATH"])
    return root


def run_pack(target, action, *, success=True):
    args = [] if action == "list" else ["--project", target]
    result = subprocess.run([sys.executable, "-B", SCRIPT, action, *args],
                            cwd=target, capture_output=True, text=True)
    assert not (target.parent / "home/host-called").exists()
    assert result.returncode == (0 if success else 1), (result.stdout, result.stderr)
    data = json.loads(result.stdout)
    assert data["schema"] == 1 and data["ok"] is success
    return data


def snapshot(root):
    """Include user files, empty directories and link targets without following links."""
    state = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            state[path] = path.readlink()
        elif path.is_file():
            state[path] = (path.read_bytes(), path.stat().st_mtime_ns)
        else:
            state[path] = None
    return state


def test_list_matches_canonical_skills_and_check_only_reports_missing(target, tmp_path):
    before = snapshot(tmp_path)
    rows = run_pack(target, "list")["skills"]
    assert len(rows) == 16
    assert [row["name"] for row in rows] == sorted(EXPECTED)
    for row in rows:
        plugin, key = EXPECTED[row["name"]]
        assert row["claude"] == f"{plugin}:{key}"
        assert row["source"] == f"plugins/{plugin}/skills/{key}/SKILL.md"
        assert (REPO / row["source"]).is_file()
        manifest = json.loads((REPO / "plugins" / plugin / "factory-module.json").read_text())
        assert row["version"] == manifest["version"]
    assert snapshot(tmp_path) == before
    report = run_pack(target, "check", success=False)
    assert report["missing"] == sorted(EXPECTED)
    assert report["created"] == report["conflicts"] == []
    assert snapshot(tmp_path) == before


def test_install_only_adds_portable_skills_and_repeat_is_read_only(target, tmp_path):
    for path in (target / ".agents/skills/personal/SKILL.md", target / ".cursor/skills/local/SKILL.md",
                 target / ".claude/settings.json", target / ".cursor/hooks.json", target / ".codex/config.toml",
                 tmp_path / "home/.agents/skills/sstack/SKILL.md"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"unmanaged\n")
    rows = run_pack(target, "list")["skills"]
    before = snapshot(tmp_path)
    report = run_pack(target, "install")
    assert report["created"] == sorted(EXPECTED)
    assert report["expected"] == 16 and report["discovery"] == "unverified"
    assert report["missing"] == report["conflicts"] == []
    installed = snapshot(tmp_path)
    additions = set()
    for row in rows:
        name = row["name"]
        file = target / ".agents/skills" / name / "SKILL.md"
        additions.update((file.parent, file))
        header, body = file.read_text().split("\n---\n", 1)
        assert row["description"].strip()
        assert header.splitlines() == ["---", f"name: {name}", f'description: {json.dumps(row["description"])}']
        assert "SSTACK_HOME" in body and "docs/hosts/runtime.md" in body
        assert row["source"] in body and row["version"] in body
    assert installed.keys() - before.keys() == additions
    assert {path: installed[path] for path in before} == before
    for action in ("check", "install"):
        assert run_pack(target, action)["created"] == []
        assert snapshot(tmp_path) == installed


@pytest.mark.parametrize("host", [".agents", ".cursor"])
def test_last_skill_collision_prevents_partial_install(target, tmp_path, host):
    file = target / host / "skills/sstack-unslop/SKILL.md"
    file.parent.mkdir(parents=True)
    file.write_text("local skill\n")
    before = snapshot(tmp_path)
    report = run_pack(target, "install", success=False)
    assert report["conflicts"] == ["sstack-unslop"] and not report["created"]
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize("relative", [
    ".agents", ".agents/skills", ".cursor/skills",
    ".agents/skills/sstack-unslop",
])
def test_symlink_prevents_all_writes(target, tmp_path, relative):
    link = target / relative
    link.parent.mkdir(parents=True, exist_ok=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    link.symlink_to(outside)
    before = snapshot(tmp_path)
    run_pack(target, "install", success=False)
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize("filename", ["SKILL.md", "local-notes.md"])
def test_drift_is_reported_and_preserved(target, tmp_path, filename):
    run_pack(target, "install")
    (target / ".agents/skills/sstack-loop" / filename).write_text("local edit\n")
    before = snapshot(tmp_path)
    for action in ("check", "install"):
        report = run_pack(target, action, success=False)
        assert report["conflicts"] == ["sstack-loop"] and not report["created"]
        assert snapshot(tmp_path) == before


@pytest.mark.parametrize("kind", ["invalid", "symlink"])
def test_invalid_or_redirected_git_metadata_prevents_install(target, tmp_path, kind):
    original = (target / ".git").rename(tmp_path / "metadata")
    if kind == "symlink":
        (target / ".git").symlink_to(original, target_is_directory=True)
    else:
        (target / ".git").write_text("invalid\n")
    before = snapshot(tmp_path)
    run_pack(target, "install", success=False)
    assert snapshot(tmp_path) == before


def test_identical_file_outside_project_cannot_stand_in_for_installed_skill(target, tmp_path):
    run_pack(target, "install")
    file = target / ".agents/skills/sstack/SKILL.md"
    file.symlink_to(file.rename(tmp_path / "outside.md"))
    before = snapshot(tmp_path)
    for action in ("check", "install"):
        report = run_pack(target, action, success=False)
        assert report["conflicts"] == ["sstack"]
        assert snapshot(tmp_path) == before


@pytest.mark.parametrize("kind", ["home", "symlink"])
def test_target_cannot_be_user_home_or_a_symlink(target, tmp_path, kind):
    if kind == "home":
        root = tmp_path / "home"
        git(root, "init", "-q")
    else:
        root = tmp_path / "alias"
        root.symlink_to(target, target_is_directory=True)
    before = snapshot(tmp_path)
    run_pack(root, "install", success=False)
    assert snapshot(tmp_path) == before
