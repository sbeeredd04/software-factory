"""Guard: force push, freeze bypass through Bash, kernel-owned files, rm expansion
(ARCHITECTURE.md AD-7, AD-11)."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import git
from test_guard import EXAMPLE, TICKET, assert_denied, bash, event, frozen, run_guard

DIR = f".factory/tickets/{TICKET}"


@pytest.fixture
def branch(project: Path) -> Path:
    git(project, "switch", "-q", "-c", "feat/x")
    return project


def no_destructive_rules(root: Path) -> None:
    (root / ".factory").mkdir(exist_ok=True)
    (root / ".factory" / "overrides.toml").write_text("[guard]\ndestructive = []\n", encoding="utf-8")


# ---------- force push ----------

@pytest.mark.parametrize("command", [
    "git -C x -c k=v push --force",
    "git -C '/a b' push -f",
    "git push origin +feat/x",
    "git push --force-with-lease origin feat/x",
    "git push --force-with-lease=feat/x origin feat/x",
    "git push --force-if-includes origin feat/x",
    "git push -uf origin feat/x",
])
def test_force_push_denied_without_rules(branch, cli, command):
    no_destructive_rules(branch)
    data, _ = bash(cli, branch, command)
    assert "without force" in assert_denied(data)


def test_force_push_denied_with_broken_overrides(branch, cli):
    (branch / ".factory").mkdir()
    (branch / ".factory" / "overrides.toml").write_text("[guard\n", encoding="utf-8")
    data, _ = bash(cli, branch, "git push -f origin feat/x")
    assert "without force" in assert_denied(data)


@pytest.mark.parametrize("command", [
    "git push origin c++fix", "git push -u origin feat/x", "git push -o ci.skip origin feat/x",
])
def test_plain_push_silent(branch, cli, command):
    no_destructive_rules(branch)
    data, raw = bash(cli, branch, command)
    assert data is None and raw == ""


# ---------- freeze bypass through Bash ----------

@pytest.mark.parametrize("command", [
    f"rm -rf {DIR}",
    "rm -rf .factory/tickets",
    "cp -r /tmp/x .factory/tickets/T-1",
    f"cp -r /tmp/x {DIR}/examples",
    f"git checkout HEAD -- {EXAMPLE}",
    f"git restore {EXAMPLE}",
    f"ln -sf /dev/null {EXAMPLE}",
    f"mv {DIR} /tmp/x",
    f"python3 tool.py --out={EXAMPLE}",
    f"rm -rf {DIR}/ex*",
    f"dd if=/dev/null of={EXAMPLE}",
])
def test_freeze_bypass_denied(project, cli, command):
    frozen(project)
    data, _ = bash(cli, project, command)
    assert "re-run intake" in assert_denied(data)


@pytest.mark.parametrize("command", [
    f"rm -rf {DIR}", f"git checkout HEAD -- {EXAMPLE}",
])
def test_intake_phase_allows_ticket_changes(project, cli, command):
    frozen(project, phase="intake")
    data, _ = bash(cli, project, command)
    assert data is None


@pytest.mark.parametrize("command", [
    f"git add {DIR}", f"git diff {EXAMPLE}", f"ls {DIR}", f"find {DIR} -name '*.md'",
    f"sed -n 1p {EXAMPLE}", f"echo x > {DIR}/story.md", f"cp {DIR}/story.md /tmp/s.md",
])
def test_reads_of_frozen_ticket_silent(project, cli, command):
    frozen(project)
    data, _ = bash(cli, project, command)
    assert data is None


# ---------- kernel-owned files ----------

KERNEL = [
    ".factory/runs/T-1.json", ".factory/installed.json",
    ".factory/intent/log.jsonl", ".factory/intent/INTENT.md",
    ".factory/audit/comments.json", ".factory/audit/drafts",
]


@pytest.mark.parametrize("target", KERNEL)
def test_file_tools_denied_on_kernel_files(project, cli, target):
    data, _ = run_guard(cli, project, event(project, "Write", file_path=target))
    assert "factory kernel state" in assert_denied(data)


@pytest.mark.parametrize("command", [
    "echo '{}' > .factory/runs/T-1.json",
    "echo x >> .factory/intent/log.jsonl",
    "rm -rf .factory/runs",
    "rm -rf .factory",
    "sed -i '' s/a/b/ .factory/installed.json",
    "rm .factory/runs/*",
    "git checkout -- .factory/intent/INTENT.md",
    "dd if=/dev/null of=.factory/runs/T-1.json",
    "cp -t .factory/runs /tmp/forged.json",
    "cp --target-directory=.factory/runs /tmp/forged.json",
    "install -t .factory/runs /tmp/forged.json",
    "rsync --remove-source-files .factory/runs/T-1.json /tmp/x",
    "sort -o .factory/runs/T-1.json /tmp/x",
    "sort --output=.factory/installed.json /tmp/x",
    "uniq /tmp/x .factory/installed.json",
    "awk 'BEGIN{print 1 > \".factory/installed.json\"}'",
    "awk -i inplace '{print}' .factory/installed.json",
    "echo {} > .factory/cache/stop.json",
    "mv .factory/cache /tmp/cache",
    "echo {} > .factory/queue/state.json",
    "rm -r .factory/queue",
])
def test_bash_denied_on_kernel_files(project, cli, command):
    data, _ = bash(cli, project, command)
    assert "factory kernel state" in assert_denied(data)


@pytest.mark.parametrize("command", [
    "cat .factory/runs/T-1.json", "git add .factory/runs/T-1.json .factory/intent/log.jsonl",
    "factory intent render", "jq .phase .factory/runs/T-1.json",
    "awk '{print}' .factory/runs/T-1.json | sort", "sort .factory/runs/T-1.json", "uniq .factory/installed.json",
])
def test_kernel_reads_silent(project, cli, command):
    data, _ = bash(cli, project, command)
    assert data is None


@pytest.mark.parametrize("path", [".factory/cache/preflight.json", ".factory/cache/stop.json", ".factory/queue/state.json"])
def test_file_tools_denied_on_the_cache_and_queue_state(project, cli, path):
    data, _ = run_guard(cli, project, event(project, "Write", file_path=path))
    assert "factory kernel state" in assert_denied(data)


@pytest.mark.parametrize("tool", ["Write", "Edit"])
def test_audit_drafts_are_writable_with_file_tools(project, cli, tool):
    data, _ = run_guard(cli, project, event(project, tool, file_path=".factory/audit/drafts/comments.json"))
    assert data is None


def test_overrides_edit_silent(project, cli):
    data, _ = run_guard(cli, project, event(project, "Edit", file_path=".factory/overrides.toml"))
    assert data is None


# ---------- rm expansion ----------

@pytest.mark.parametrize("command", [
    "rm -fr ~/*", 'rm -rf "$HOME"', "rm -rf ${HOME}/x", "rm -rf /etc/*", "rm -rf /*",
])
def test_rm_expanded_targets_denied(project, cli, command):
    data, _ = bash(cli, project, command)
    assert "inside the repo" in assert_denied(data)


@pytest.mark.parametrize("command", [
    "rm -rf /tmp/*", "rm -rf $PWD/build", "rm -rf ./build/*", "rm -rf $OTHER/x",
])
def test_rm_expanded_inside_silent(branch, cli, command):
    data, _ = bash(cli, branch, command)
    assert data is None
