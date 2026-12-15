"""Preflight probes and the base smoke check (DE14, DE15)."""

from __future__ import annotations

import json
from pathlib import Path

from conftest import git

UNATTENDED = {"FACTORY_UNATTENDED": "1", "CLAUDE_CODE_SESSION_ID": "alone"}


def ready(project: Path, cli, test: str = "test -f README.md", probes: str = '["git", "disk", "project"]') -> None:
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    overrides = project / ".factory" / "overrides.toml"
    overrides.write_text(overrides.read_text() + f"\n[autopilot]\nprobes = {probes}\nmin_free_gb = 0\n")
    cli(project, "config", "set-checks", "--test", test)
    cli(project, "repair")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "setup")


def test_a_green_base_passes_and_the_smoke_is_cached_per_sha(project, cli):
    ready(project, cli)
    code, data, _ = cli(project, "preflight")
    assert code == 0 and data["ok"] is True and data["smoke"]["status"] == "pass", data
    again = cli(project, "preflight")[1]
    assert again["smoke"]["cached"] is True
    cache = json.loads((project / ".factory" / "cache" / "smoke.json").read_text(encoding="utf-8"))
    assert list(cache["results"]) == [data["base_sha"]]
    assert "factory-smoke" not in git(project, "worktree", "list")


def test_a_red_base_fails_closed_with_an_ask(project, cli):
    ready(project, cli, test="false")
    data = cli(project, "preflight")[1]
    assert data["ok"] is False and data["smoke"]["status"] == "fail" and data["ask"].startswith("Action and target:")


def test_a_missing_remote_fails_the_remote_probe(project, cli):
    ready(project, cli, probes='["remote"]')
    data = cli(project, "preflight")[1]
    assert data["ok"] is False and data["probes"][0]["name"] == "remote"


def test_a_local_bare_remote_passes(project, cli, tmp_path):
    ready(project, cli, probes='["remote"]')
    bare = tmp_path / "remote.git"
    git(tmp_path, "init", "-q", "--bare", str(bare))
    git(project, "remote", "add", "origin", str(bare))
    git(project, "push", "-q", "origin", "main")
    assert cli(project, "preflight")[1]["ok"] is True


def test_no_test_command_skips_the_smoke_and_says_so(project, cli):
    code, _, _ = cli(project, "setup")
    overrides = project / ".factory" / "overrides.toml"
    overrides.write_text(overrides.read_text() + '\n[autopilot]\nprobes = []\n')
    data = cli(project, "preflight")[1]
    assert data["smoke"]["status"] == "skipped" and "not checked" in data["smoke"]["note"]



def test_unattended_begin_requires_preflight(project, cli):
    ready(project, cli)
    code, data, _ = cli(project, "begin", "t1", "--session", "s1", "--ask", "Fix the greeting.", env=UNATTENDED)
    assert code == 1 and data["error"]["code"] == "preflight_required", data
    assert cli(project, "preflight")[1]["ok"] is True
    code, data, _ = cli(project, "begin", "t1", "--session", "s1", "--ask", "Fix the greeting.", env=UNATTENDED)
    assert code == 0, data


def test_an_old_pass_reruns_the_probes(project, cli):
    ready(project, cli)
    assert cli(project, "preflight", env={"FACTORY_NOW": "2026-01-01T00:00:00Z"})[1]["ok"] is True
    later = {**UNATTENDED, "FACTORY_NOW": "2026-01-01T00:31:00Z"}
    overrides = project / ".factory" / "overrides.toml"
    overrides.write_text(overrides.read_text().replace("min_free_gb = 0", "min_free_gb = 100000"))  # the disk filled
    code, data, _ = cli(project, "begin", "t1", "--session", "s1", "--ask", "Fix the greeting.", env=later)
    assert code == 1 and data["error"]["code"] == "preflight_required", data
    record = json.loads((project / ".factory" / "cache" / "preflight.json").read_text(encoding="utf-8"))
    assert record["at"] == "2026-01-01T00:31:00Z" and record["ok"] is False


def test_a_crash_mid_preflight_leaves_no_older_pass(project, cli):
    ready(project, cli)
    assert cli(project, "preflight")[1]["ok"] is True
    git(project, "commit", "-q", "--allow-empty", "-m", "move the base")
    (project / ".factory" / "cache" / "smoke.json").write_text("{not json", encoding="utf-8")
    code, _data, _ = cli(project, "preflight")
    assert code != 0
    record = json.loads((project / ".factory" / "cache" / "preflight.json").read_text(encoding="utf-8"))
    assert record["ok"] is False


def test_an_empty_probe_list_fails(project, cli):
    ready(project, cli, probes="[]")
    data = cli(project, "preflight")[1]
    assert data["ok"] is False and data["probes"][0]["name"] == "probes"
