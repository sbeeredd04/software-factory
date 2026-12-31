"""A proven command runs only for an authorized merge while its rule is active."""

import shlex
import sys

import pytest

import test_landing_commands as mirror
from conftest import CLI, git
from test_authority import UNATTENDED
from test_land import TIMEOUT, finish, land, record, settled, start


@pytest.fixture
def tracked_command(cli, project, tmp_path, monkeypatch):
    # A marker outside both checkouts survives even if land restores the tree.
    marker = tmp_path / "mirror-ran"
    monkeypatch.setattr(mirror, "MIRROR", mirror.MIRROR + f"\nPath({str(marker)!r}).touch()\n")
    name = mirror.proven(cli, project, tmp_path)
    marker.unlink()

    def verify(check="test -s b.txt"):
        lane = start(cli, project, "copy", check)
        mirror.checked(finish(cli, lane, "copy", {"b.txt": "1\n"}), name, "pass")
        marker.unlink()  # verify ran the command, so a fresh marker would mean land did too
        return lane

    return name.removeprefix("principle "), marker, verify


def test_refusing_local_land_and_recording_an_external_merge_skip_commands(cli, project, tmp_path, tracked_command):
    _, marker, verify = tracked_command
    lane = verify()
    tip = git(project, "rev-parse", "dev")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    code, refused, _ = cli(lane, "land", "copy", "--session", "copy", *TIMEOUT, env=UNATTENDED)
    assert code == 1 and refused["error"]["code"] == "remote_required", refused
    assert not marker.exists() and git(project, "rev-parse", "dev") == tip and settled(project)

    git(project, "remote", "remove", "origin")
    code, waiting, _ = cli(lane, "land", "copy", "--session", "copy", *TIMEOUT, env=UNATTENDED)
    assert code == 0 and waiting["merge_ready"] and not waiting["landed"], waiting
    assert not marker.exists() and git(project, "rev-parse", "dev") == tip and settled(project)

    git(project, "merge", "--no-ff", "-qm", "director merge", "factory/copy")
    merged = git(project, "rev-parse", "dev")
    assert cli(lane, "run", "claim", "copy", "--session", "next", env=UNATTENDED)[0] == 0
    code, receipt, _ = cli(lane, "land", "copy", "--session", "next", *TIMEOUT, env=UNATTENDED)
    assert code == 0 and receipt["landed"] and receipt["phase"] == "done", receipt
    assert receipt["evidence"] == [] and not marker.exists()
    assert git(project, "rev-parse", "dev") == receipt["merge"] == merged and settled(project)


def test_retiring_a_rule_during_earlier_checks_prevents_command_execution(cli, project, tracked_command):
    pid, marker, verify = tracked_command
    retire = shlex.join([sys.executable, str(CLI), "--project", str(project), "intent", "append",
                         "--type", "note", "--supersedes", pid, "--text", "Retire the mirror rule."])
    lane = verify(f"if test -e .git/MERGE_HEAD; then {retire} || exit 1; fi\ntest -s b.txt")
    tip = git(project, "rev-parse", "dev")
    code, refused = land(cli, lane, "copy")
    assert code == 1 and refused["error"]["code"] == "unbound_verdict", refused
    assert not cli(project, "principle", "show")[1]["enforced"] and not marker.exists()
    run = record(project, "copy")
    assert (run["phase"], run["attempts"]) == ("integrate", 0)
    assert git(project, "rev-parse", "dev") == tip and settled(project)
    assert not (project / ".factory/cache/land.json").exists()
