"""The guard and words no shell reads: a quoted heredoc that feeds factory assume, strike, intent append or a pull request body.

Commands here are only passed to the guard as strings; none is ever run.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import PLUGIN
from factory_cli import guard
from factory_cli.common import Context
from test_authority import UNATTENDED
from test_authority_grants import guard as hook
from test_land import integration

FORCE = "git push --force origin factory/t1"
SAID = "- History stays (git push --force stays off), because others work on the branch"
ASSUME = "factory assume t1 --session s1"
PR = 'gh pr create --base dev --head factory/t1 --title "fix(calc): strings; no rewrite" --body-file -'


READ = [
    f"factory assume t1 --session $CLAUDE_CODE_SESSION_ID <<'TEXT'\n{SAID}\nTEXT",
    f"factory assume t1 --session \"${{CLAUDE_CODE_SESSION_ID}}\" <<'TEXT'\n{SAID}\nTEXT",
    f"cd src && {ASSUME} <<'TEXT'\n{SAID}\nTEXT",
    f"{ASSUME} <<'TEXT'\n- Strings are read as integers\nTEXT\n\n{ASSUME} --limits <<'LIMITS'\n{SAID}\nLIMITS",
    f"factory strike t1 2 --session s1 <<\"TEXT\"\n{SAID}\nTEXT\ngit status",
    f"{PR} <<'FACTORY_PR_BODY'\n## Decided alone\n{SAID}\nFACTORY_PR_BODY",
    f"gh pr edit 12 --title 'fix(calc): strings' --body-file - <<'BODY'\n{SAID}\nBODY",
    f"gh issue create --repo owner/name --title \"bug: add\" --body-file - <<'FACTORY_BUG_BODY'\n{SAID}\nFACTORY_BUG_BODY",
    f"cd ../lane-t1 && gh pr comment 12 --body-file - <<'BODY'\n{SAID}\nBODY",
]


def decision(project: Path, command: str) -> str | None:
    return guard.bash_decision(Context(project=project, plugin_root=PLUGIN), command, project)


@pytest.mark.parametrize("command", READ)
def test_words_given_to_a_command_that_only_reads_them_are_not_commands(project: Path, command: str):
    """Every leading call of this kind is read as the call alone, also after a cd, with the session id from the
    environment, several in a row, and for the body of a pull request."""
    assert decision(project, command) is None


def test_an_unattended_session_may_say_the_same_words(cli, project: Path):
    """Assumptions and pull request bodies are written mostly by sessions that run alone."""
    integration(cli, project)
    for command in READ:
        assert hook(cli, project, command, env=UNATTENDED) is None, command


@pytest.mark.parametrize("command", [
    f"{ASSUME} <<'TEXT'\nfine\nTEXT\n{FORCE}",                                  # after the end mark
    f"{ASSUME} <<'TEXT'\nfine\nTEXT\n{ASSUME} <<'TEXT'\nfine\nTEXT\n{FORCE}",   # after the second end mark
    f"{ASSUME} <<'TEXT'\nfine\nTEXT\n{ASSUME} <<'TEXT' | sh\n{FORCE}\nTEXT",     # the second call is piped on
    f"{ASSUME} <<'TEXT' && {FORCE}\nfine\nTEXT",                                 # a second command on the line
    f"{ASSUME} <<'TEXT' \\\n; {FORCE}\nfine\nTEXT",                              # the line goes on
    f"factory assume t1 --session $({FORCE}) <<'TEXT'\nfine\nTEXT",              # run by the shell in the call itself
    f"{ASSUME} <<-'TEXT'\nfine\n\tTEXT\n{FORCE}",                               # another kind of end mark
    f"sh <<'TEXT'; {ASSUME} <<'B'\n{FORCE}\nTEXT\nfine\nB",                      # two heredocs, the first for a shell
    f"cat <<'A'\n{ASSUME} <<'TEXT'\nA\n{FORCE}\nTEXT",                           # the call is itself only words
    f"git status\n{ASSUME} <<'TEXT'\nfine\nTEXT\n{FORCE}",
    f"cd src && {ASSUME} <<'TEXT'\nfine\nTEXT\n{FORCE}",
    f"cd src && sh <<'TEXT'\n{FORCE}\nTEXT",
    f"cd $({FORCE}) && {ASSUME} <<'TEXT'\nfine\nTEXT",
    f"{PR} <<'BODY'\nfine\nBODY\n{FORCE}",
    f"{PR} <<'BODY' | sh\n{FORCE}\nBODY",
    f"{PR} <<BODY\n$({FORCE})\nBODY",                                           # unquoted: the shell expands the body
    f"gh pr create --body-file - <<'BODY'\nfine\nBODY\ngh pr edit 1 --body-file - <<'BODY'; {FORCE}\nfine\nBODY",
])
def test_what_the_shell_would_run_around_such_words_is_still_checked(project: Path, command: str):
    """The words end at the first end mark, and a line that is more than one such call is read whole, with all below it."""
    assert decision(project, command) == guard.FORCE_REASON
