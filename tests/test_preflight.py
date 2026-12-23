"""Preflight probes and the base smoke check (DE14, DE15)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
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


TOOL = ".venv/bin/check"


def tooled(project: Path, cli, greeting: str = "hello", test: str = TOOL) -> None:
    """A project whose test command lies in a folder that git ignores, as after python -m venv or npm install."""
    (project / ".gitignore").write_text(".venv/\n", encoding="utf-8")
    (project / "greeting.txt").write_text(f"{greeting}\n", encoding="utf-8")
    tool = project / TOOL
    tool.parent.mkdir(parents=True)
    tool.write_text("#!/bin/sh\necho ran >> README.md\ngrep -qx hello greeting.txt\n", encoding="utf-8")
    tool.chmod(0o755)
    ready(project, cli, test=test)


def moved(project: Path) -> str:
    """Work on a branch while main goes on. Returns the new tip of main."""
    git(project, "commit", "-q", "--allow-empty", "-m", "merged meanwhile")
    git(project, "switch", "-q", "-c", "feat/x", "HEAD~1")
    return git(project, "rev-parse", "main")


def begin_alone(project: Path, cli):
    return cli(project, "begin", "t1", "--session", "s1", "--ask", "Fix the greeting.", env=UNATTENDED)[:2]


def test_a_test_command_in_an_ignored_folder_runs_in_the_clean_checkout(project, cli):
    """A scratch worktree lacks .venv and node_modules, so a green base was called red and nothing could start."""
    tooled(project, cli)
    data = cli(project, "preflight")[1]
    assert (data["ok"], data["smoke"]["status"], data["smoke"]["ran_in"]) == (True, "pass", "checkout"), data
    assert git(project, "status", "--short") == ""  # what the tests write there is put back
    assert begin_alone(project, cli)[0] == 0


def test_a_red_base_is_red_in_the_checkout_too(project, cli):
    tooled(project, cli, greeting="bye")
    data = cli(project, "preflight")[1]
    assert (data["ok"], data["smoke"]["status"]) == (False, "fail") and "red base" in data["ask"], data
    assert begin_alone(project, cli)[1]["error"]["code"] == "preflight_required"


def test_a_base_that_could_not_be_tested_is_not_called_red_and_starts_nothing(project, cli):
    tooled(project, cli)
    assert cli(project, "preflight")[1]["ok"] is True
    tip = moved(project)
    code, data = begin_alone(project, cli)
    said = data["error"]["message"]
    assert (code, data["error"]["code"]) == (1, "untested_base") and "red base" not in said and ".venv/" in said, data
    data = cli(project, "preflight")[1]
    assert (data["ok"], data["smoke"]["status"], data["smoke"]["ran_in"]) == (False, "untested", "scratch"), data
    step = f"git switch --detach {tip[:12]}"
    assert step in data["smoke"]["help"] and step in begin_alone(project, cli)[1]["error"]["message"]
    event = {"session_id": "alone", "cwd": str(project), "tool_name": "Bash", "tool_input": {"command": step}}
    assert cli(project, "guard", stdin=json.dumps(event), env=UNATTENDED)[1] is None  # the session may take the step it is told
    git(project, *step.split()[1:])
    assert cli(project, "preflight")[1]["ok"] is True
    code, data = begin_alone(project, cli)
    assert (code, data["base_sha"]) == (0, tip), data


def test_a_lane_lacks_what_git_ignores_too(project, cli, tmp_path):
    """The step named there is one for the main checkout, and what passes in it counts for the lane."""
    tooled(project, cli, test=f"cat {TOOL}")  # exits 1, not 127, where the folder is missing
    lane = tmp_path / "lane"
    git(project, "worktree", "add", "-q", "-b", "factory/t1", str(lane))
    data = cli(lane, "preflight")[1]
    assert (data["ok"], data["smoke"]["status"]) == (False, "untested") and f"cd {project}" in data["smoke"]["help"], data
    assert cli(project, "preflight")[1]["smoke"]["ran_in"] == "checkout"
    code, data = begin_alone(lane, cli)
    assert code == 0, data


def test_an_edit_in_the_checkout_does_not_turn_a_red_base_green(project, cli):
    ready(project, cli, test="grep -qx fixed README.md")
    (project / "README.md").write_text("fixed\n", encoding="utf-8")
    data = cli(project, "preflight")[1]
    assert (data["ok"], data["smoke"]["status"], data["smoke"]["ran_in"]) == (False, "fail", "scratch"), data


def test_a_red_result_is_run_again_and_a_green_one_holds_for_its_commands_only(project, cli, tmp_path):
    """The cause can lie outside the commit: a database that was down. It stayed red until somebody committed something."""
    up = tmp_path / "up"
    ready(project, cli, test=f"test -e {up}")
    assert cli(project, "preflight")[1]["smoke"]["status"] == "fail"
    up.touch()
    data = cli(project, "preflight")[1]
    assert (data["ok"], data["smoke"]["cached"]) == (True, False), data
    cli(project, "config", "set-checks", "--test", "false")
    assert cli(project, "preflight")[1]["smoke"]["status"] == "fail"


@pytest.mark.parametrize("test, more, helps", [("no-such-tool-anywhere", (), "install what it needs"),
                                               ("sleep 30", ("--timeout", "1"), "--timeout SECONDS")])
def test_a_command_that_did_not_do_its_work_says_nothing_about_the_base(project, cli, test: str, more: tuple, helps: str):
    ready(project, cli, test=test)
    data = cli(project, "preflight", *more)[1]
    assert (data["ok"], data["smoke"]["status"]) == (False, "untested") and helps in data["ask"], data


@pytest.mark.parametrize("command", [("begin", "t1", "--session", "s", "--ask", "Fix it."), ("run", "claim", "t1", "--session", "s"),
                                     ("preflight",)], ids=["begin", "claim", "preflight"])
@pytest.mark.parametrize("env", [None, UNATTENDED], ids=["attended", "unattended"])
def test_a_command_that_refuses_without_a_set_up_writes_nothing(project, cli, command: tuple, env: dict | None):
    assert cli(project, *command, env=env)[0] == 1
    assert not (project / ".factory").exists()


def test_an_empty_probe_list_fails(project, cli):
    ready(project, cli, probes="[]")
    data = cli(project, "preflight")[1]
    assert data["ok"] is False and data["probes"][0]["name"] == "probes"
