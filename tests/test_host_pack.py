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


@pytest.mark.parametrize("prior,other", [
    (b"0.8.2-rc.2", b"local note"),
    (b"1.2.3+build.007", b"1.2.3-.."),
    (b"1.2.3-rc.5+local.4", b"03.2.1"),
    (b"1.2.3-01a.0", b"1.2.3-01"),
])
def test_upgrade_distinguishes_version_only_changes_without_replacing_local_skills(target, tmp_path, prior, other):
    entries = run_pack(target, "list")["skills"]
    run_pack(target, "install")
    root = target / ".agents/skills"
    names = [row["name"] for row in entries]
    for entry in entries:
        path = root / entry["name"] / "SKILL.md"
        path.write_bytes(path.read_bytes().replace(entry["version"].encode(), prior))
    before = snapshot(tmp_path)
    clean = run_pack(target, "check", success=False)
    assert clean["conflicts"] == clean["version_only"] == names and clean["other_conflicts"] == []
    assert snapshot(tmp_path) == before

    (root / names[0] / "SKILL.md").write_bytes((root / names[0] / "SKILL.md").read_bytes() + b"Local guidance\n")
    (root / names[1] / "notes.md").write_text("Keep this file")
    (target / ".cursor/skills" / names[2]).mkdir(parents=True)
    path = root / names[3] / "SKILL.md"
    path.write_bytes(path.read_bytes().replace(prior, other))
    before = snapshot(tmp_path)
    for action in ("check", "install"):
        report = run_pack(target, action, success=False)
        assert report["conflicts"] == names and report["created"] == []
        assert report["other_conflicts"] == names[:4] and report["version_only"] == names[4:]
        assert "Local guidance" not in json.dumps(report)
        assert snapshot(tmp_path) == before


def test_local_version_pin_blocks_otherwise_missing_installation(target, tmp_path):
    first, second, *_ = run_pack(target, "list")["skills"]
    run_pack(target, "install")
    root = target / ".agents/skills"
    pin = root / first["name"] / "SKILL.md"
    pin.write_bytes(pin.read_bytes().replace(first["version"].encode(), b"1.2.3-private"))
    missing = root / second["name"]
    (missing / "SKILL.md").unlink()
    missing.rmdir()
    before = snapshot(tmp_path)
    report = run_pack(target, "install", success=False)
    assert report["missing"] == [second["name"]] and report["created"] == []
    assert report["version_only"] == report["conflicts"] == [first["name"]]
    assert report["other_conflicts"] == []
    assert snapshot(tmp_path) == before


def previous_pack(target):
    old = target.parent / "previous release"
    old.mkdir()
    git(old, "init", "-q")
    report = run_pack(old, "install")
    (old / "entries.json").write_text(json.dumps(report))
    return old


def preview(target, old, *, success):
    before = snapshot(target.parent)
    result = subprocess.run([sys.executable, "-B", SCRIPT, "preview", "--previous", old, "--project", target],
                            cwd=target, capture_output=True, text=True)
    assert snapshot(target.parent) == before
    assert result.returncode == (0 if success else 1), (result.stdout, result.stderr)
    assert "private note" not in result.stdout + result.stderr
    data = json.loads(result.stdout)
    assert data["schema"] == 1 and data["ok"] is success
    return data


def test_preview_compares_the_two_releases_and_preserves_local_edits(target):
    old = previous_pack(target)
    run_pack(target, "install")
    prior, local = (root / ".agents/skills" for root in (old, target))
    assert preview(target, old, success=True)["current"] == sorted(EXPECTED)
    for name in ("sstack-loop", "sstack-help", "sstack-improve"):
        path = prior / name / "SKILL.md"
        path.write_bytes(path.read_bytes() + b"old wording")
    (local / "sstack-loop/SKILL.md").write_bytes((prior / "sstack-loop/SKILL.md").read_bytes())
    for name in ("sstack-help", "sstack-report", "sstack-personal"):
        path = local / name / "SKILL.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text("private note")
    (local / "sstack-setup/SKILL.md").unlink()
    (local / "sstack-setup").rmdir()
    report = preview(target, old, success=False)
    assert report["update"] == ["sstack-loop"]
    assert report["local"] == ["sstack-report"]
    assert report["conflicts"] == ["sstack-help"]
    assert report["missing"] == ["sstack-setup"]
    assert "sstack-improve" in report["current"]
    assert "sstack-personal" not in json.dumps(report)


def test_preview_tracks_retirements_and_new_collisions_by_previous_inventory(target):
    old = previous_pack(target)
    run_pack(target, "install")
    manifest = json.loads((old / "entries.json").read_text())
    prior, local = (root / ".agents/skills" for root in (old, target))
    for name in ("sstack-archive", "sstack-inbox", "sstack-draft"):
        manifest["created"].append(name)
        (prior / name).mkdir()
        body = f"---\nname: {name}\n---\nEarlier skill.\n"
        (prior / name / "SKILL.md").write_text(body)
        if name != "sstack-draft":
            (local / name).mkdir()
            (local / name / "SKILL.md").write_text(body if name == "sstack-inbox" else "private note")
    for name in ("sstack-report", "sstack-loop"):
        manifest["created"].remove(name)
        (prior / name / "SKILL.md").unlink()
        (prior / name).rmdir()
    manifest["expected"] = len(manifest["created"])
    (old / "entries.json").write_text(json.dumps(manifest))
    (local / "sstack-loop/SKILL.md").unlink()
    (local / "sstack-loop").rmdir()
    report = preview(target, old, success=False)
    assert report["removed_upstream"] == ["sstack-archive", "sstack-draft", "sstack-inbox"]
    assert report["conflicts"] == ["sstack-archive"]
    assert report["retire"] == ["sstack-inbox"]
    assert report["retired"] == ["sstack-draft"]
    assert report["add"] == ["sstack-loop"]
    assert report["collisions"] == ["sstack-report"]


@pytest.mark.parametrize("fault", ["alias", "partial", "duplicate", "redirect", "traversal", "invalid"])
def test_preview_rejects_ambiguous_baselines_without_disclosing_paths(target, fault):
    old = previous_pack(target)
    receipt = old / "entries.json"
    data = json.loads(receipt.read_text())
    if fault == "alias":
        target = old
    elif fault == "partial":
        (old / ".agents/skills/sstack-help/SKILL.md").unlink()
    elif fault == "redirect":
        receipt.symlink_to(receipt.rename(old.parent / "private note"))
    elif fault == "invalid":
        receipt.write_text("private note")
    else:
        data["created"][2] = data["created"][1] if fault == "duplicate" else "../../private note"
        receipt.write_text(json.dumps(data))
    error = preview(target, old, success=False)
    assert "error" in error and str(old) not in json.dumps(error)


def test_preview_rejects_an_alias_of_the_edited_project(target):
    original = previous_pack(target)
    alias = original.with_name(original.name.swapcase())
    if not alias.exists() or not alias.samefile(original):
        pytest.skip("This volume treats the two spellings as different directories.")
    path = original / ".agents/skills/sstack-loop/SKILL.md"
    path.write_bytes(path.read_bytes() + b"private note")
    assert "error" in preview(original, alias, success=False)


def test_preview_treats_a_second_host_or_extra_file_as_a_collision(target):
    old = previous_pack(target)
    run_pack(target, "install")
    (target / ".agents/skills/sstack-help/notes.md").write_text("private note")
    other = target / ".cursor/skills/sstack-loop"
    other.mkdir(parents=True)
    (other / "SKILL.md").write_text("private note")
    path = target / ".agents/skills/sstack-report/SKILL.md"
    path.symlink_to(path.rename(target.parent / "outside"))
    assert preview(target, old, success=False)["collisions"] == ["sstack-help", "sstack-loop", "sstack-report"]


def interrupted_upgrade(target):
    old = previous_pack(target)
    run_pack(target, "install")
    git(target, "config", "user.name", "Test")
    git(target, "config", "user.email", "test@example.invalid")
    files = [".agents/skills/" + n + "/SKILL.md" for n in ("sstack-loop", "sstack-help", "sstack-design")]
    contents = {path: (target / path).read_bytes() for path in files}
    for path in files:
        earlier = contents[path] + b"previous default\n"
        (old / path).write_bytes(earlier)
        (target / path).write_bytes(earlier)
    git(target, "add", ".agents")
    git(target, "commit", "-qm", "Reviewed old release")
    (target / files[0]).write_bytes(contents[files[0]])
    git(target, "add", files[0])
    return old, contents


def staged_preview(target, previous, *, success):
    before = snapshot(target.parent)
    result = subprocess.run([sys.executable, "-B", SCRIPT, "preview", "--staged", "--previous", previous,
                             "--project", target], cwd=target, capture_output=True, text=True)
    assert snapshot(target.parent) == before
    assert result.returncode == (0 if success else 1), (result.stdout, result.stderr)
    assert "private note" not in result.stdout + result.stderr
    data = json.loads(result.stdout)
    assert data["ok"] is success
    return data


def test_preview_identifies_the_staged_subset_and_remaining_entries(target):
    old, contents = interrupted_upgrade(target)
    (target / "unrelated").write_text("private note")
    git(target, "add", "unrelated")
    result = staged_preview(target, old, success=True)
    assert result["staged"] == ["sstack-loop"]
    assert result["update"] == ["sstack-design", "sstack-help"]
    assert result["index_conflicts"] == result["base_conflicts"] == []
    for path, body in contents.items():
        (target / path).write_bytes(body)
    git(target, "add", ".agents")
    result = staged_preview(target, old, success=True)
    assert result["staged"] == ["sstack-design", "sstack-help", "sstack-loop"] and result["update"] == []


@pytest.mark.parametrize("change", ["hidden", "assume", "skip", "mode", "unstaged", "sibling", "other-host"])
def test_staged_preview_checks_every_copy_before_resuming(target, change):
    old, contents = interrupted_upgrade(target)
    name = "sstack-loop"
    path = next(iter(contents))
    if change == "mode":
        git(target, "config", "core.filemode", "false")
        git(target, "update-index", "--chmod=+x", path)
    elif change == "unstaged":
        name = "sstack-design"
        path = list(contents)[2]
        (target / path).write_bytes(contents[path])
    elif change in ("sibling", "other-host"):
        extra = target / (".cursor" if change == "other-host" else ".agents") / "skills" / name / "extra.md"
        extra.parent.mkdir(parents=True, exist_ok=True)
        extra.write_text("private note")
        git(target, "add", str(extra))
        extra.unlink()
        if change == "other-host":
            extra.parent.rmdir()
    else:
        (target / path).write_text("private note")
        git(target, "add", path)
        (target / path).write_bytes(contents[path])
        if change != "hidden":
            git(target, "update-index", "--assume-unchanged" if change == "assume" else "--skip-worktree", path)
    assert preview(target, old, success=True)["ok"]
    result = staged_preview(target, old, success=False)
    assert result["index_conflicts"] == [name] and not result["staged"]


def test_staged_preview_requires_the_reviewed_starting_release(target):
    old, _ = interrupted_upgrade(target)
    git(target, "commit", "-qm", "Unexpected partial commit")
    assert staged_preview(target, old, success=False)["base_conflicts"] == ["sstack-loop"]


@pytest.mark.parametrize("layer", ["index", "base"])
@pytest.mark.parametrize("host", [".Cursor/skills", ".cursor/Skills", ".Agents/skills"])
def test_staged_preview_detects_competing_host_spellings_even_off_disk(target, host, layer):
    old, _ = interrupted_upgrade(target)
    git(target, "config", "core.ignorecase", "false")
    note = target / "memo"
    note.write_text("private note")
    blob = git(target, "hash-object", "-w", "--", "memo")
    note.unlink()
    alias = f"{host}/sstack-design/memo"
    git(target, "update-index", "--add", "--cacheinfo", f"100644,{blob},{alias}")
    if layer == "base":
        pending = ".agents/skills/sstack-loop/SKILL.md"
        git(target, "restore", "--staged", "--", pending)
        git(target, "commit", "-qm", "Existing host alias")
        git(target, "add", pending)
        git(target, "update-index", "--force-remove", "--", alias)
    result = staged_preview(target, old, success=False)
    assert result[f"{layer}_conflicts"] == ["sstack-design"]


@pytest.mark.parametrize("alias", [".Cursor", ".cursor/Skills", ".cursor/notes"])
def test_staged_preview_distinguishes_a_blocked_parent_from_a_sibling(target, alias):
    old, _ = interrupted_upgrade(target)
    note = target / "memo"
    note.write_text("private note")
    blob = git(target, "hash-object", "-w", "--", "memo")
    note.unlink()
    git(target, "update-index", "--add", "--cacheinfo", f"100644,{blob},{alias}")
    sibling = alias == ".cursor/notes"
    result = staged_preview(target, old, success=sibling)
    if not sibling:
        assert "directory" in result["error"] and not result["staged"]


def test_staged_preview_refuses_changed_inventory_even_after_clean_retirement(target):
    old, _ = interrupted_upgrade(target)
    receipt = old / "entries.json"
    manifest = json.loads(receipt.read_text())
    manifest["created"].append("sstack-earlier")
    manifest["expected"] += 1
    receipt.write_text(json.dumps(manifest))
    folder = old / ".agents/skills/sstack-earlier"
    folder.mkdir()
    (folder / "SKILL.md").write_text("---\nname: sstack-earlier\n---\nEarlier skill.\n")
    assert preview(target, old, success=True)["retired"] == ["sstack-earlier"]
    result = staged_preview(target, old, success=False)
    assert result["staged"] == [] and "inventory" in result["error"]


def test_staged_preview_does_not_certify_an_alternate_index(target, monkeypatch):
    old, _ = interrupted_upgrade(target)
    monkeypatch.setenv("GIT_INDEX_FILE", str(target / "private note"))
    assert "index" in staged_preview(target, old, success=False)["error"]


def test_staged_preview_needs_a_committed_baseline(target):
    old = previous_pack(target)
    run_pack(target, "install")
    git(target, "add", ".agents")
    assert "HEAD" in staged_preview(target, old, success=False)["error"]


@pytest.mark.parametrize("name", ["sstack-help", "sstack-loop", "sstack-report"])
def test_staged_preview_protects_local_permissions_on_changed_entries(target, name):
    old, _ = interrupted_upgrade(target)
    path = target / ".agents/skills" / name / "SKILL.md"
    path.chmod(0o400)
    assert preview(target, old, success=True)["ok"]
    changed = name != "sstack-report"
    result = staged_preview(target, old, success=not changed)
    assert result["permission_conflicts"] == ([name] if changed else [])
    assert result["staged"] == ([] if changed else ["sstack-loop"])
