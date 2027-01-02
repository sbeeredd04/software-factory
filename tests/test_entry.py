"""Single personal entry exercised in an isolated home without a host process."""
import json
import subprocess
import sys

import pytest

from conftest import REPO

SCRIPT = REPO / "scripts/entry.py"
BODY = (REPO / "docs/hosts/personal/SKILL.md").read_bytes()
CLAUDE = ".claude/skills/sstack/SKILL.md"
AGENTS = ".agents/skills/sstack/SKILL.md"
LINK = ".local/share/sstack/entry"
RECEIPT = LINK + ".json"


@pytest.fixture
def home(tmp_path, monkeypatch):
    directory = tmp_path / "private home"
    directory.mkdir()
    guards = tmp_path / "guards"
    guards.mkdir()
    for name in ("claude", "codex", "cursor", "cursor-agent"):
        guard = guards / name
        guard.write_text('#!/bin/sh\necho blocked > "$HOME/host-called"\nexit 99\n')
        guard.chmod(0o755)
    monkeypatch.setenv("HOME", str(directory))
    monkeypatch.setenv("PATH", str(guards))
    return directory


def invoke(home, *args, ok=True):
    result = subprocess.run([sys.executable, "-I", "-B", SCRIPT, *args], cwd=home.parent,
                            capture_output=True, text=True)
    assert not (home / "host-called").exists()
    assert result.returncode == (0 if ok else 1), (result.stdout, result.stderr)
    assert not result.stderr
    assert all(token not in result.stdout for token in (str(home), str(REPO), "private note"))
    report = json.loads(result.stdout)
    assert report["ok"] is ok
    return report


def snapshot(home):
    return {p: p.readlink() if p.is_symlink() else (p.read_bytes(), p.stat().st_mtime_ns)
            if p.is_file() else None for p in home.rglob("*")}


def test_one_entry_can_be_planned_checked_reused_and_removed(home):
    assert invoke(home)["missing"] == ["claude", "agents", "runtime"]
    invoke(home, "check", ok=False)
    assert not snapshot(home)
    assert invoke(home, "install")["created"] == ["claude", "agents", "runtime"]
    assert (home / CLAUDE).read_bytes() == (home / AGENTS).read_bytes() == BODY
    assert (home / LINK).is_symlink() and (home / LINK).resolve() == REPO
    assert str(home).encode() not in (home / RECEIPT).read_bytes()
    installed = snapshot(home)
    assert invoke(home, "check")["discovery"] == "unverified"
    assert not invoke(home, "install")["created"]
    assert snapshot(home) == installed
    assert invoke(home, "remove")["removed"] == ["claude", "agents", "runtime"]
    assert not any((home / target).exists() for target in (CLAUDE, AGENTS, LINK, RECEIPT))
    assert not invoke(home, "remove")["removed"]


@pytest.mark.parametrize("target", [
    CLAUDE, AGENTS, LINK, RECEIPT, ".cursor/skills/sstack", ".claude/commands/sstack.md",
    ".agents/skills/sstack/notes.md", ".claude/skills/sstack", ".local/share",
])
def test_personal_install_preflights_every_target(home, target):
    path = home / target
    path.parent.mkdir(parents=True)
    path.write_text("private note")
    before = snapshot(home)
    for action in ("plan", "install", "check", "remove"):
        invoke(home, action, ok=False)
        assert snapshot(home) == before


@pytest.mark.parametrize("target", [".claude", ".agents/skills", ".local/share", AGENTS, LINK, RECEIPT])
def test_personal_install_refuses_redirected_paths(home, target):
    outside = home.parent / "elsewhere"
    outside.mkdir()
    path = home / target
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(outside)
    before = snapshot(home)
    invoke(home, "install", ok=False)
    assert snapshot(home) == before and not snapshot(outside)


@pytest.mark.parametrize("target", [AGENTS, CLAUDE, LINK, RECEIPT])
def test_personal_remove_preserves_later_changes(home, target):
    invoke(home, "install")
    path = home / target
    path.unlink()
    if target == LINK:
        path.symlink_to(home.parent)
    else:
        path.write_text("private note")
    before = snapshot(home)
    for action in ("remove", "install", "check"):
        invoke(home, action, ok=False)
        assert snapshot(home) == before


def test_personal_remove_keeps_matching_preexisting_files_and_runtime(home):
    entry = home / CLAUDE
    entry.parent.mkdir(parents=True)
    entry.write_bytes(BODY)
    link = home / LINK
    link.parent.mkdir(parents=True)
    link.symlink_to(REPO)
    other = home / ".claude/commands/own.md"
    other.parent.mkdir()
    other.write_text("private note")
    before = snapshot(home)
    assert invoke(home, "install")["created"] == ["agents"]
    assert invoke(home, "remove")["removed"] == ["agents"]
    assert not (home / AGENTS).exists()
    assert all(snapshot(home)[k] == v for k, v in before.items())


def test_failed_personal_install_rolls_back_new_files_and_folders(home, monkeypatch):
    import runpy

    entry = runpy.run_path(str(SCRIPT))["entry"]

    def refused(*args, **kwargs):
        raise PermissionError("link refused")

    monkeypatch.setattr(type(home), "symlink_to", refused)
    with pytest.raises(PermissionError):
        entry("install")
    assert not snapshot(home)


def test_failed_personal_removal_restores_original_entries(home, monkeypatch):
    import runpy

    invoke(home, "install")
    before = snapshot(home)
    entry = runpy.run_path(str(SCRIPT))["entry"]
    rename = type(home).rename

    def refuse_last(path, destination):
        if path == home / RECEIPT:
            raise PermissionError("receipt refused")
        return rename(path, destination)

    monkeypatch.setattr(type(home), "rename", refuse_last)
    with pytest.raises(PermissionError):
        entry("remove")
    assert snapshot(home) == before


def test_remove_does_not_claim_an_identical_unowned_installation(home):
    invoke(home, "install")
    (home / RECEIPT).unlink()
    before = snapshot(home)
    assert not invoke(home, "remove")["removed"]
    assert snapshot(home) == before


def test_personal_remove_never_rewrites_a_locally_edited_receipt(home):
    invoke(home, "install")
    receipt = home / RECEIPT
    receipt.write_bytes(receipt.read_bytes() + b"\n")
    before = snapshot(home)
    assert "receipt" in invoke(home, "remove", ok=False)["conflicts"]
    assert snapshot(home) == before


def test_one_runtime_inspects_separate_projects_without_project_entries(home, monkeypatch):
    import os

    invoke(home, "install")
    monkeypatch.setenv("PATH", os.environ["PATH"] + os.pathsep + os.defpath)
    runtime = home / LINK / "plugins/factory/bin/sstack"
    assert runtime.resolve() == (REPO / "plugins/factory/bin/sstack").resolve()
    for name in ("alpha", "beta"):
        root = home.parent / name
        root.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        if name == "alpha":
            (root / "PRINCIPLES.md").write_text("Local notes")
        before = snapshot(root)
        data = json.loads(subprocess.check_output([sys.executable, "-I", "-B", runtime, "readiness"], cwd=root))
        assert data["project"]["principle_sources"] == (["PRINCIPLES.md"] if name == "alpha" else [])
        assert snapshot(root) == before
