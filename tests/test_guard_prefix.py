"""Which program a line runs: the guard reads past everything that may stand before it (shell.unwrap, ARCHITECTURE.md AD-11).

Commands here are only passed to the guard as strings; none is ever run.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import PLUGIN, git

from factory_cli import guard, shell
from factory_cli.common import Context
from test_land import integration

BEFORE = [
    "if true; then {}; fi", "if true\nthen\n  {}\nfi", "if ! true; then ls; elif true; then ls; else {}; fi",
    "for r in a b; do {}; done", "while true; do {}; break; done", "until {}; do sleep 1; done", "{{ {}; }}", "! {}", "({})",
    "case $x in a|b) {} ;; esac", "publish() {{ {}; }}; publish", "function publish {{ {}; }}",
    "A=1 {}", "sudo -u me {}", "sudo -nu me {}", "doas {}", "command {}", "env -u B A=1 {}", "/usr/bin/env {}", "nohup {} &", "exec {}",
    "builtin {}", "time -p {}", "timeout 60 {}", "timeout -k 5 --signal=KILL 60 {}", "timeout -s KILL 1m {}", "timeout -k5s 60 {}", "sudo -uroot {}", "gtimeout 60 {}",
    "nice {}", "nice -n 5 {}", "ionice -c 2 -n 7 {}", "stdbuf -oL {}", "stdbuf -o L {}", "setsid -w {}", "caffeinate -i {}",
    "caffeinate -dimst 60 {}", "watch -n 2 {}", "watch '{}'", "echo a | xargs -n 1 {}", "ls | xargs -0I % {}",
    "eval '{}'", "eval {}", "bash -c '{}'", "bash -euo pipefail -c '{}'", "if true; then nice timeout 5 sh -c '! {}'; fi",
]


def decision(project: Path, command: str) -> str | None:
    return guard.bash_decision(Context(project=project, plugin_root=PLUGIN), command, project)


@pytest.mark.parametrize("before", BEFORE)
def test_nothing_that_stands_before_a_program_hides_it(project: Path, before: str):
    """The same rule answers for the bare command and behind every keyword and wrapper: here on the default branch."""
    assert decision(project, before.format("git push --force origin fix/x")) == guard.FORCE_REASON
    assert "'main'" in (decision(project, before.format("git commit -m x")) or "")
    assert "outside the project" in (decision(project, before.format("rm -rf /opt/data")) or "")


@pytest.mark.parametrize("before", BEFORE)
def test_the_same_prefixes_stop_no_right_work(project: Path, before: str):
    """What an agent does all day behind an if, a loop or a timeout: commit and push on a branch of its own."""
    git(project, "switch", "-q", "-c", "fix/x")
    for command in ("git commit -m x", "git push origin fix/x", "rm -rf build", "git status"):
        assert decision(project, before.format(command)) is None, command


def test_unattended_the_merge_is_seen_behind_a_prefix(cli, project: Path, monkeypatch):
    integration(cli, project)
    git(project, "branch", "factory/t1")
    monkeypatch.setenv("FACTORY_UNATTENDED", "1")
    for before in ("if true; then {}; fi", "nice {}", "{{ {}; }}", "while true; do {}; break; done", "timeout 9 {}"):
        for command, words in (("git merge factory/t1", "only factory land"), ("git push origin dev", "only factory land"),
                               ("claude -p x", "another agent"), ("sudo ls", "environment"), ("env -i ls", "environment"),
                               ("gh pr merge 3", "only factory land merges"), ("crontab -l", "schedule")):
            assert words in (decision(project, before.format(command)) or ""), before.format(command)


def test_unattended_a_question_about_a_program_does_not_start_it(cli, project: Path, monkeypatch):
    integration(cli, project)
    monkeypatch.setenv("FACTORY_UNATTENDED", "1")
    for command in ("if command -v codex >/dev/null; then echo yes; fi", "env -C src/ui ls", "timeout 60 env A=1 pytest -q"):
        assert decision(project, command) is None, command


@pytest.mark.parametrize("command", [
    "echo 'if so, then git push --force origin main'", "echo if true then git push --force origin main",
    "grep -rn 'then git commit' .", "grep -rn \"; git push --force\" docs | head", "printf 'do git push --force\\n; rm -rf /opt/x\\n'",
    "git commit -m 'then git push --force; rm -rf /opt/x'",
    "git commit -m \"fix: say why\n\nif git push --force is used, deny it\nthen git push origin main; rm -rf /opt/x\n\" && git status",
    "git commit -m \"$(cat <<'EOF'\nfix(guard): it said \"don't\"\n\ntime git push --force origin main\nEOF\n)\"",
    "git status  # don't git push --force; rm -rf /opt/x",
])
def test_words_in_an_argument_are_no_command(project: Path, command: str):
    """A message, a pattern or a line to print may name any command, on one line or on several."""
    git(project, "switch", "-q", "-c", "fix/x")
    assert decision(project, command) is None


@pytest.mark.parametrize("command", [
    "git commit -m \"a\n\nb\" && {}", "git commit -m 'a\nb'\n{}", "# don't\n{}\n# can't", "cat > a <<EOF\ndon't\nEOF\n{}\ncat > b <<EOF\ndon't\nEOF",
    "x=\"$(grep \"don't\" a)\"\n{}\necho 'ok'", "echo 'open\n{}", "sh <<'EOF'\nit's\n{}\nEOF", "bash -c '\ncd .\n{}\n'", "echo a#b; {}",
    "echo \\\"; {}; echo \\\"",
])
def test_a_quote_over_several_lines_hides_no_command_behind_it(project: Path, command: str):
    git(project, "switch", "-q", "-c", "fix/x")
    assert decision(project, command.format("git push --force origin fix/x")) == guard.FORCE_REASON


@pytest.mark.parametrize("command", [
    "git switch -c fix/x && if ! git diff --cached --quiet; then git commit -m x; fi",
    "git switch -c fix/x && if ! git diff --cached --quiet; then\n  git commit -m x\nfi",
    "git switch -c fix/x && for f in a b; do git add $f && git commit -m x; done",
    "if git switch -c fix/x; then git commit -m x; fi", "if ! git switch fix/y; then git switch -c fix/y && git commit -m x; fi",
])
def test_a_branch_made_first_counts_inside_an_if_or_a_loop(project: Path, command: str):
    """What stands behind then or do runs only when the command before it worked, as behind &&."""
    assert decision(project, command) is None


@pytest.mark.parametrize("command", [
    "if ! git switch -c fix/x; then git commit -m x; fi", "! git switch -c fix/x && git commit -m x",
    "if git switch -c fix/x; then ls; else git commit -m x; fi", "until git switch -c fix/x; do git commit -m x; done",
])
def test_a_branch_that_was_not_made_counts_for_nothing(project: Path, command: str):
    assert "'main'" in (decision(project, command) or "")


def test_unwrap_says_what_it_took_off():
    before, words = shell.unwrap("if ! A=1 timeout -k 5 60 env -i git push".split())
    assert words == ["git", "push"]
    assert before == [("if", []), ("!", []), ("timeout", ["-k", "5"]), ("env", ["-i"])]
    assert shell.unwrap(["for", "f", "in", "git", "push"])[1] == []


def test_the_words_of_a_loop_are_read_where_its_commands_use_them(project: Path):
    """What stands behind for is no command, so a command in the loop is read once for each word."""
    git(project, "switch", "-q", "-c", "fix/y")
    for command, words in (("for d in build /opt/data; do rm -rf $d; done", "outside the project"), ("for b in fix/x main; do git push origin $b; done", "'main'"),
                           ("for b in fix/x main; do git switch $b && git commit -m x; done", "'main'"),
                           ("for d in /opt; do for n in a b; do rm -rf $d/$n; done; done", "outside the project")):
        assert words in (decision(project, command) or ""), command
    for command in ("for d in build dist; do rm -rf $d; done", "for i in $(seq 3); do rm -rf $i; done", "for b in fix/x fix/y; do git push origin $b; done"):
        assert decision(project, command) is None, command
