"""PreToolUse guard (ARCHITECTURE.md AD-7, AD-11): deny or stay silent, never allow or ask."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from conftest import PLUGIN, git
from factory_cli import guard
from factory_cli.common import Context, dumps

TICKET = "T-1"
EXAMPLE = f".factory/tickets/{TICKET}/examples/accept-basic.md"
LOCK = f".factory/tickets/{TICKET}/examples.lock"


def frozen(root: Path, phase: str | None = "build", lock: bool = True) -> None:
    examples = root / ".factory" / "tickets" / TICKET / "examples"
    examples.mkdir(parents=True)
    (examples / "accept-basic.md").write_text("given a, expect b\n", encoding="utf-8")
    if lock:
        (examples.parent / "examples.lock").write_text('{"schema": 1, "files": {}}\n')
    if phase is not None:
        runs_dir = root / ".factory" / "runs"
        runs_dir.mkdir(parents=True)
        record = {"schema": 1, "ticket": TICKET, "phase": phase, "history": []}
        (runs_dir / f"{TICKET}.json").write_text(dumps(record), encoding="utf-8")


def event(root: Path, tool: str, cwd: Path | None = None, **tool_input: str) -> str:
    return json.dumps({
        "hook_event_name": "PreToolUse", "tool_name": tool,
        "tool_input": tool_input, "cwd": str(cwd or root),
    })


def run_guard(cli, root: Path, payload: str):
    code, data, raw = cli(root, "guard", stdin=payload)
    assert code == 0
    return data, raw


def bash(cli, root: Path, command: str, cwd: Path | None = None):
    return run_guard(cli, root, event(root, "Bash", cwd, command=command))


def assert_denied(data) -> str:
    out = data["hookSpecificOutput"]
    assert out["hookEventName"] == "PreToolUse"
    assert out["permissionDecision"] == "deny"
    reason = out["permissionDecisionReason"]
    assert "ask" not in reason.lower()
    return reason


@pytest.fixture
def branch(project: Path) -> Path:
    git(project, "switch", "-q", "-c", "feat/x")
    return project


# ---------- frozen examples ----------

@pytest.mark.parametrize("tool,key", [
    ("Write", "file_path"), ("Edit", "file_path"), ("MultiEdit", "file_path"),
    ("NotebookEdit", "notebook_path"),
])
def test_file_tools_denied_on_frozen_example(project, cli, tool, key):
    frozen(project)
    data, _ = run_guard(cli, project, event(project, tool, **{key: str(project / EXAMPLE)}))
    assert "intent entry" in assert_denied(data)


def test_write_to_lock_denied(project, cli):
    frozen(project)
    data, _ = run_guard(cli, project, event(project, "Write", file_path=LOCK))
    assert_denied(data)


def test_relative_path_from_subdir_denied(project, cli):
    frozen(project)
    sub = project / "src"
    sub.mkdir()
    data, _ = run_guard(cli, project, event(project, "Edit", sub, file_path=f"../{EXAMPLE}"))
    assert_denied(data)


def test_frozen_lock_without_run_denied(project, cli):
    frozen(project, phase=None)
    data, _ = run_guard(cli, project, event(project, "Write", file_path=EXAMPLE))
    assert_denied(data)


def test_intake_phase_allows_example_edit(project, cli):
    frozen(project, phase="intake")
    data, raw = run_guard(cli, project, event(project, "Write", file_path=EXAMPLE))
    assert data is None and raw == ""


def test_draft_examples_without_lock_or_run_silent(project, cli):
    frozen(project, phase=None, lock=False)
    data, _ = run_guard(cli, project, event(project, "Write", file_path=EXAMPLE))
    assert data is None


def test_other_ticket_files_silent(project, cli):
    frozen(project)
    data, _ = run_guard(
        cli, project, event(project, "Write", file_path=f".factory/tickets/{TICKET}/story.md"),
    )
    assert data is None


@pytest.mark.parametrize("command", [
    f"echo x > {EXAMPLE}",
    f"echo x >> {EXAMPLE}",
    f"echo x | tee {EXAMPLE}",
    f"sed -i '' 's/a/b/' {EXAMPLE}",
    f"sed -i.bak s/a/b/ {EXAMPLE}",
    f"mv {EXAMPLE} /tmp/x.md",
    f"cp /tmp/x.md {EXAMPLE}",
    f"rm {EXAMPLE}",
    f"truncate -s 0 {EXAMPLE}",
    f"git status && rm -f {LOCK}",
    f"rm .factory/tickets/{TICKET}/examples/*",
    f"pytest --junitxml={EXAMPLE} tests",
    f"python3 -m pytest tests && rm {EXAMPLE}",
])
def test_bash_writes_to_frozen_example_denied(project, cli, command):
    frozen(project)
    data, _ = bash(cli, project, command)
    assert "re-run intake" in assert_denied(data)


@pytest.mark.parametrize("command", [
    f"cat {EXAMPLE}",
    f"cp {EXAMPLE} /tmp/copy.md",
    f"grep accept {EXAMPLE} > /tmp/out.txt",
    f"factory verify-lock {TICKET}",
    f"python3 -m pytest -q {EXAMPLE}",
    f"pytest .factory/tickets/{TICKET}/examples",
    f"PYTHONPATH=. python3 -m pytest .factory/tickets/{TICKET}/examples/*",
])
def test_bash_reads_of_frozen_example_silent(project, cli, command):
    frozen(project)
    data, _ = bash(cli, project, command)
    assert data is None


# ---------- destructive patterns ----------

@pytest.mark.parametrize("command,expect", [
    ("git push --force origin feat/x", "without force"),
    ("git -C ../other push -f origin feat/x", "without force"),
    ("git push origin +feat/x", "without force"),
])
def test_destructive_patterns_denied(branch, cli, command, expect):
    data, _ = bash(cli, branch, command)
    assert expect in assert_denied(data)


def test_destructive_rules_come_from_overrides(branch, cli):
    (branch / ".factory").mkdir()
    (branch / ".factory" / "overrides.toml").write_text(
        '[guard]\ndestructive = [{ pattern = "make\\\\s+nuke", instead = "Run make clean." }]\n',
    )
    data, _ = bash(cli, branch, "make nuke")
    assert assert_denied(data) == "Run make clean."


# ---------- default branch ----------

@pytest.mark.parametrize("command", [
    "git commit -m 'msg'",
    "git add . && git commit -am wip",
    "git push",
    "git push origin",
    "git push -u origin HEAD",
])
def test_commit_or_push_on_default_branch_denied(project, cli, command):
    data, _ = bash(cli, project, command)
    assert "git switch -c" in assert_denied(data)


@pytest.mark.parametrize("command", [
    "git push origin main",
    "git push origin feat/x:main",
    "git push origin HEAD:refs/heads/main",
    "git push --all origin",
])
def test_push_targeting_default_branch_denied(branch, cli, command):
    data, _ = bash(cli, branch, command)
    assert_denied(data)


def test_default_branch_from_config(branch, cli):
    (branch / ".factory").mkdir()
    (branch / ".factory" / "overrides.toml").write_text('[run]\ndefault_branch = "feat/x"\n')
    data, _ = bash(cli, branch, "git commit -m wip")
    assert "'feat/x'" in assert_denied(data)


def test_branch_protection_can_be_turned_off(project, cli):
    (project / ".factory").mkdir()
    (project / ".factory" / "overrides.toml").write_text("[guard]\nprotect_default_branch = false\n")
    data, _ = bash(cli, project, "git commit -m wip")
    assert data is None


# ---------- rm outside the repo ----------

@pytest.mark.parametrize("command", [
    "rm -rf /usr/local/share/thing",
    "rm -fr ~/somewhere",
    "rm -r --verbose /opt/data",
    "ls && rm -rf build/ /etc/thing",
    "rm -rf /tmp",
])
def test_rm_outside_repo_denied(project, cli, command):
    data, _ = bash(cli, project, command)
    assert "inside the repo" in assert_denied(data)


def test_rm_can_be_turned_off(project, cli):
    (project / ".factory").mkdir()
    (project / ".factory" / "overrides.toml").write_text("[guard]\nrm_outside_repo = false\n")
    data, _ = bash(cli, project, "rm -rf /opt/data")
    assert data is None


def test_rm_parent_of_repo_denied_in_process(project, monkeypatch):
    # tmp_path itself sits under the system temp dir, so hide the temp roots here.
    monkeypatch.setattr(guard, "TEMP_ROOTS", ())
    monkeypatch.setattr(guard.tempfile, "gettempdir", lambda: "/nonexistent-temp-root")
    ctx = Context(project=project, plugin_root=PLUGIN)
    tokens = guard.segments("rm -rf ../sibling")[0]
    assert "inside the repo" in guard.rm_block(ctx, tokens, project, project)


# ---------- routine work stays silent ----------

ROUTINE = [
    "git status", "git status --short", "git diff", "git log --oneline -5",
    "git push origin feat/x", "git push -u origin feat/x", "git push origin HEAD",
    "git commit -m 'feat: add thing'", "git switch -c feat/y", "git fetch origin",
    "git rebase origin/main", "git pull --rebase origin main",
    "pytest", "python3 -m pytest tests -q", "npm test", "make lint",
    "rm -rf build/", "rm -rf ./dist node_modules", "rm -f out.txt", "rm file.txt",
    "rm -rf /tmp/x", "rm -rf /private/tmp/x", "rm -rf /var/folders/ab/cd/T/x",
    f"rm -rf {tempfile.gettempdir()}/scratch", "rm -rf $(mktemp -d)", "rm -rf $TMPDIR/x",
    "rm -rf ../*.log", "rm /etc/thing",
    "cat README.md", "ls -la", "echo hi > notes.txt", "grep -r foo src | head",
    "factory run show T-1", "factory status", "gh pr create --fill",
    "echo 'unterminated", "",
]


@pytest.mark.parametrize("command", ROUTINE)
def test_routine_commands_silent(branch, cli, command):
    data, raw = bash(cli, branch, command)
    assert data is None and raw == ""


def test_rm_in_subdirectory_of_repo_silent(branch, cli):
    sub = branch / "pkg"
    sub.mkdir()
    data, _ = bash(cli, branch, "rm -rf ../build", cwd=sub)
    assert data is None


def test_other_tools_silent(project, cli):
    data, _ = run_guard(cli, project, event(project, "Read", file_path=EXAMPLE))
    assert data is None


# ---------- faults never block ----------

@pytest.mark.parametrize("payload", ["not json", "[]", "", '{"tool_name": "Bash"}'])
def test_bad_events_silent(project, cli, payload):
    data, raw = run_guard(cli, project, payload)
    assert data is None and raw == ""


def test_corrupt_config_stays_silent(project, cli):
    (project / ".factory").mkdir()
    (project / ".factory" / "overrides.toml").write_text("[guard\n")
    data, raw = bash(cli, project, "git status")
    assert data is None and raw == ""


def test_a_corrupt_mark_store_counts_as_unattended_and_denies_a_commit(project, cli):
    (project / ".factory" / "autopilot").mkdir(parents=True)
    (project / ".factory" / "autopilot" / "sessions.json").write_text("{")
    git(project, "switch", "-q", "-c", "dev")
    data, _ = bash(cli, project, "git commit -m wip")
    assert "only factory land" in data["hookSpecificOutput"]["permissionDecisionReason"]


def test_never_outputs_allow_or_ask(project, cli):
    data, _ = bash(cli, project, "git commit -m wip")
    assert data["hookSpecificOutput"]["permissionDecision"] not in ("allow", "ask")


def test_segments_split_compound_commands():
    parts = guard.segments("a && b || c; d | e\nf")
    assert [p[0] for p in parts] == ["a", "b", "c", "d", "e", "f"]


def _no_temp(monkeypatch) -> None:
    monkeypatch.setattr(guard, "TEMP_ROOTS", ())
    monkeypatch.setattr(guard.tempfile, "gettempdir", lambda: "/nonexistent-temp-root")


@pytest.mark.parametrize("command,sub", [
    ("rm -rf build/", ""), ("rm -rf ../build", "pkg"), ("rm -rf .", ""),
])
def test_rm_inside_repo_silent_in_process(project, monkeypatch, command, sub):
    _no_temp(monkeypatch)
    ctx = Context(project=project, plugin_root=PLUGIN)
    cwd = project / sub if sub else project
    cwd.mkdir(exist_ok=True)
    assert guard.rm_block(ctx, guard.segments(command)[0], cwd, project) is None


# ---------- cd inside the command ----------

def test_cd_to_feature_worktree_commit_silent(project, cli, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    git(other, "init", "-q", "-b", "feat/z")
    data, _ = bash(cli, project, f"cd {other} && git commit -m x")
    assert data is None


def test_cd_to_default_branch_repo_commit_denied(branch, cli, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    git(other, "init", "-q", "-b", "main")
    data, _ = bash(cli, branch, f"cd {other} && git commit -m x")
    assert_denied(data)


def test_cd_into_examples_then_rm_denied(project, cli):
    frozen(project)
    data, _ = bash(cli, project, f"cd .factory/tickets/{TICKET}/examples && rm accept-basic.md")
    assert_denied(data)


def test_cd_to_unknown_dir_skips_relative_checks(project, cli):
    frozen(project)
    data, _ = bash(cli, project, "cd $SOMEWHERE && rm accept-basic.md && git commit -m x")
    assert data is None


def test_unknown_home_user_stays_silent(project, cli):
    data, raw = bash(cli, project, "echo x > ~nosuchuser_zz/f")
    assert data is None and raw == ""
