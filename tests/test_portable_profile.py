"""Portable setup must not treat a host's settings as factory-owned state."""
import json

import pytest

from conftest import git


def ok(cli, project, *args):
    code, out, _ = cli(project, *args)
    assert code == 0, out
    return out


def test_portable_setup_repair_resume_and_fresh_checkout(cli, project, tmp_path):
    result = ok(cli, project, "setup", "--portable", "--commit")
    assert result["profile"] == "portable" and not any(result["merged"].values())
    assert all(f.startswith(".factory/") for f in result["committed"]["files"])
    assert ok(cli, project, "setup", "--commit")["committed"]["sha"] is None
    assert not git(project, "status", "--porcelain")
    clone = tmp_path / "fresh"
    git(project, "clone", "-q", str(project), str(clone))
    for root in (project, clone):
        assert ok(cli, root, "repair")["remaining"] == []
        doctor = ok(cli, root, "doctor")
        assert doctor["healthy"] and doctor["profile"] == "portable"
        assert "hook" in " ".join(doctor["recommendations"]).lower()
        assert not any((root / name).exists() for name in (".claude", ".codex", ".cursor", ".agents"))
    ok(cli, clone, "begin", "trees", "--session", "one", "--lane", "fast", "--ask", "Add trees")
    code, _, _ = cli(clone, "begin", "trees", "--session", "two")
    assert code != 0
    assert not (clone / ".claude").exists()


@pytest.mark.parametrize("body", ["{}", "unrelated invalid JSON"])
def test_unmanaged_settings_are_never_read_changed_or_committed(cli, project, body):
    path = project / ".claude/settings.json"
    path.parent.mkdir()
    path.write_text(body)
    ok(cli, project, "setup", "--portable", "--commit")
    ok(cli, project, "repair")
    assert ok(cli, project, "doctor")["healthy"]
    ok(cli, project, "uninstall")
    assert path.read_text() == body
    assert not git(project, "ls-files", ".claude")
    assert git(project, "status", "--porcelain") == "?? .claude/"


def test_existing_claude_profile_cannot_be_silently_converted(cli, project):
    ok(cli, project, "setup", "--commit")
    path = project / ".claude/settings.json"
    before = path.read_bytes()
    code, data, _ = cli(project, "setup", "--portable")
    assert code != 0 and data["error"]["code"] == "profile_conflict"
    assert before == path.read_bytes() and not git(project, "status", "--porcelain")
    path.unlink()
    assert not ok(cli, project, "doctor")["healthy"]
    assert not ok(cli, project, "repair")["remaining"] and path.exists()


def test_lost_profile_repair_does_not_select_another_host(cli, project):
    ok(cli, project, "setup", "--portable", "--commit")
    marker = project / ".factory/installed.json"
    marker.unlink()
    assert not ok(cli, project, "doctor")["healthy"]
    assert not ok(cli, project, "repair")["remaining"]
    assert json.loads(marker.read_text())["profile"] == "portable"
    assert not (project / ".claude").exists()


def test_invalid_profile_and_foreign_settings_records_are_not_repaired_away(cli, project):
    ok(cli, project, "setup", "--portable")
    path = project / ".factory/installed.json"
    good = json.loads(path.read_text())
    for replacement in ({"profile": "unexpected"}, {"settings_added": {"deny": ["Bash(x)"]}},
                        {"pending_settings": {"merge": {}}}):
        broken = json.dumps({**good, **replacement})
        path.write_text(broken)
        assert not ok(cli, project, "doctor")["healthy"]
        assert ok(cli, project, "repair")["remaining"]
        assert path.read_text() == broken
        assert not (project / ".claude").exists()


def test_conflicting_or_missing_uncommitted_record_cannot_install_claude(cli, project):
    ok(cli, project, "setup", "--portable")
    marker = project / ".factory/installed.json"
    marker.unlink()
    assert ok(cli, project, "repair")["remaining"]
    assert not (project / ".claude").exists()
    ok(cli, project, "setup", "--portable", "--commit")
    good = json.loads(marker.read_text())
    malformed = {"settings_added": {**good["settings_added"], "extraKnownMarketplaces": []}}
    for doc in ({}, {k: v for k, v in good.items() if k != "profile"}, {**good, **malformed}):
        marker.write_text(json.dumps(doc))
        assert ok(cli, project, "repair")["remaining"]
        assert cli(project, "setup")[0] != 0
        assert not (project / ".claude").exists()


def test_missing_record_uses_home_checkout_in_a_lane(cli, project, tmp_path):
    ok(cli, project, "setup", "--portable", "--commit")
    lane = tmp_path / "lane"
    git(project, "worktree", "add", "-qb", "older", str(lane), "HEAD~")
    marker = project / ".factory/installed.json"
    marker.unlink()
    path = lane / ".claude/settings.json"
    path.parent.mkdir()
    path.write_text("unmanaged")
    ok(cli, lane, "repair")
    assert json.loads(marker.read_text())["profile"] == "portable"
    assert path.read_text() == "unmanaged" and not (project / ".claude").exists()


def test_portable_does_not_launch_or_schedule_a_host(cli, project):
    ok(cli, project, "setup", "--portable")
    for args in (("waker", "--print", "loop"), ("wake", "--command", "false")):
        code, response, _ = cli(project, "autopilot", *args)
        assert code != 0 and response["error"]["code"] == "wake_refused"
    assert not (project / ".factory/autopilot/waker.json").exists()


def test_no_label_only_renewal_of_an_identified_claim(cli, project):
    ok(cli, project, "setup", "--portable", "--commit")
    args = ("begin", "pines", "--session", "one", "--lane", "fast", "--ask", "Add pines")
    assert cli(project, *args, env={"CLAUDE_CODE_SESSION_ID": "alpha"})[0] == 0
    code, response, _ = cli(project, *args)
    assert code != 0 and response["error"]["code"] == "claimed_by_other"


def test_sensitive_host_paths_always_raise_review_tier():
    from factory_cli.tier import classify
    cfg = {"medium_lines": 10, "high_lines": 100, "protected_paths": []}
    for path in (".agents/skills/sstack/SKILL.md", ".codex/config.toml", ".cursor/hooks.json",
                 ".cursor/permissions.json", ".grok/skills/start/SKILL.md"):
        assert classify({path: 1}, cfg)[0] == "high"
    assert classify({"src/example.py": 1}, cfg)[0] == "low"


def test_cross_host_calls_cannot_use_the_lane_restart_exception(monkeypatch):
    from factory_cli import claims
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    plain = {"session": "builder", "worktree": "lane", "portable": True}
    identified = {**plain, "host_session": "first"}
    assert not claims.usable(plain, "builder", "lane", True, "another")
    assert not claims.usable(identified, "builder", "lane", True)
    assert not claims.usable(identified, "other", "lane", True)
    assert claims.usable(identified, "new", "lane", True, "restarted")
    assert claims.usable(plain, "builder", "lane", True)
    assert claims.usable({"session": "builder", "host_session": "first"}, "builder")


@pytest.mark.parametrize("name", ["authority.toml", "installed.json"])
def test_portable_host_adds_review_for_its_installation_and_authority(cli, project, name):
    ok(cli, project, "setup", "--portable", "--commit")
    ok(cli, project, "begin", "report", "--session", "reader", "--lane", "fast", "--ask", "Check risk")
    path = project / ".factory" / name
    with path.open("a") as f:
        f.write("\n")
    git(project, "add", "-f", ".factory/" + name)
    result = ok(cli, project, "tier", "report", "--session", "reader")
    assert result["computed"] == "high"
    assert any(name in line for line in result["reasons"])
