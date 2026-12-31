"""A proven command can catch a break that neither lane makes alone."""

import pytest

from conftest import git
from factory_cli import principle_checks
from test_land import TIMEOUT, finish, integration, land, record, settled, start
from test_principle_checks import break_patch, principle

COMMAND = "python3 -B -m unittest mirror"
MIRROR = """
import unittest
from pathlib import Path

class Mirror(unittest.TestCase):
    def test_copy(self):
        source, copy = Path("a.txt"), Path("b.txt")
        if Path(".git/MERGE_HEAD").exists():
            Path("README.md").write_text("check output")
        self.assertTrue(source.is_file())
        if Path("testdata/require_copy").exists():
            self.assertTrue(copy.is_file(), "copy now required")
        if copy.exists():
            self.assertEqual(source.read_text(), copy.read_text(), "stale copy")
"""


def proven(cli, project, tmp_path):
    integration(cli, project)
    pid = principle(cli, project, "The source must exist and any copy must match.")
    (project / "mirror.py").write_text(MIRROR, encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "mirror check")
    patch = break_patch(project, tmp_path, "b.txt", "wrong\n")
    code, data, _ = cli(project, "principle", "prove", pid, "--command", COMMAND, "--break", str(patch))
    assert code == 0 and data["proven"], data
    return f"principle {pid}"


def checked(data, name, expected):
    entry, = [row for row in data["evidence"] if row["check"] == name]
    assert (entry["command"], entry["result"]) == (COMMAND, expected), entry
    return entry["detail"]


def test_land_rechecks_both_lanes_together_and_accepts_a_repair(cli, project, tmp_path):
    name = proven(cli, project, tmp_path)
    source = start(cli, project, "source", "grep -qx 2 a.txt")
    # A preceding check's edits would hide the mismatch if they leaked into the command.
    copy = start(cli, project, "copy", "test -s b.txt && { test ! -e .git/MERGE_HEAD || cp a.txt b.txt; }")
    checked(finish(cli, source, "source", {"a.txt": "2\n"}), name, "pass")
    (copy / "testdata").mkdir()
    checked(finish(cli, copy, "copy", {"b.txt": "1\n", "testdata/require_copy": "yes\n"}), name, "pass")
    code, first = land(cli, source, "source")
    assert code == 0 and first["landed"], first
    checked(first, name, "pass")

    code, rejected = land(cli, copy, "copy")
    assert code == 0 and not rejected["landed"] and rejected["phase"] == "build", rejected
    assert "stale copy" in checked(rejected, name, "fail")
    assert name in rejected["next_step"] and "factory verify copy" in rejected["next_step"]
    assert record(project, "copy")["attempts"] == 1
    assert git(project, "rev-parse", "dev") == first["merge"] and settled(project)
    assert (project / "README.md").read_text() == "test\n"
    assert not (project / "b.txt").exists()
    assert not (project / ".factory/cache/land.json").exists()

    git(copy, "merge", "-qm", "bring in the new source", "dev")
    (copy / "b.txt").write_text("2\n", encoding="utf-8")
    git(copy, "commit", "-qam", "refresh copy")
    code, fresh, _ = cli(copy, "verify", "copy", "--session", "copy", *TIMEOUT)
    assert code == 0 and fresh["verdict"] == "pass", fresh
    code, fixed = land(cli, copy, "copy")
    assert code == 0 and fixed["landed"] and fixed["phase"] == "done", fixed
    checked(fixed, name, "pass")
    assert (project / "b.txt").read_text() == "2\n" and settled(project)


def test_land_compares_a_red_command_with_the_current_tip(cli, project, tmp_path):
    name = proven(cli, project, tmp_path)
    lane = start(cli, project, "copy", "test -s b.txt")
    checked(finish(cli, lane, "copy", {"b.txt": "1\n"}), name, "pass")
    git(project, "rm", "-q", "a.txt")
    git(project, "commit", "-qm", "remove the source")
    code, data = land(cli, lane, "copy")
    assert code == 0 and data["landed"], data
    assert "fails on the base too" in checked(data, name, "inconclusive")
    assert record(project, "copy")["attempts"] == 0 and settled(project)


@pytest.mark.parametrize("outcome", [
    {"result": "error", "code": None, "detail": "timeout after 1s, twice"},
    {"result": "fail", "code": 126, "detail": "cannot execute"},
    {"result": "fail", "code": 127, "detail": "runner missing"},
])
def test_unavailable_command_is_inconclusive_without_retrying_on_base(monkeypatch, tmp_path, outcome):
    def unavailable(command, tree, timeout):
        assert (command, tree, timeout) == (COMMAND, tmp_path, 1)
        return outcome

    monkeypatch.setattr(principle_checks, "run_shell", unavailable)
    item = principle_checks.command_item(tmp_path, "principle I1", COMMAND, None, 1)
    assert item == {"check": "principle I1", "command": COMMAND, "result": "inconclusive", "detail": outcome["detail"]}
