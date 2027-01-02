"""Exercise the real launcher. Count interpreter starts instead of timing CI."""
import json
import os
import subprocess
import sys

from conftest import CLI
from test_status import _fake_python


def launch(cwd, *args, **overrides):
    env = dict(os.environ)
    for key in ("FACTORY_REEXECUTED", "FACTORY_FAKE_PYTHON", "FACTORY_PYTHON"):
        env.pop(key, None)
    return subprocess.run(
        [sys.executable, str(CLI.with_name("sstack")), *args],
        cwd=cwd, env={**env, **overrides}, capture_output=True, timeout=20,
    )


def test_sstack_starts_python_once(tmp_path):
    (tmp_path / "sitecustomize.py").write_text(
        'with open("starts", "a") as marker:\n    marker.write("1")\n'
    )
    result = launch(tmp_path, "--help", PYTHONPATH=str(tmp_path))
    assert result.returncode == 0 and result.stdout.startswith(b"usage: sstack ")
    assert (tmp_path / "starts").read_text() == "1"


def test_sstack_keeps_factory_interpreter_selection(tmp_path):
    chosen, marker = tmp_path / "chosen-python", tmp_path / "selected"
    _fake_python(tmp_path, chosen.name, marker)
    result = launch(tmp_path, "improve", "--help", FACTORY_FAKE_PYTHON="3.9", FACTORY_PYTHON=str(chosen))
    assert marker.exists()
    assert result.returncode == 0 and result.stdout.startswith(b"usage: sstack improve ")


def test_sstack_help_gives_a_first_step_before_setup(tmp_path):
    result = launch(tmp_path, "help", CLAUDE_PROJECT_DIR="")
    assert result.returncode == 0 and not result.stderr
    guide = json.loads(result.stdout)
    assert "sstack readiness" in guide["first"] and "sstack diagnose" in guide["first"]
    assert guide["personal"] == {"Claude Code": "/sstack", "Codex": "$sstack", "Cursor": "/sstack"}
    assert guide["in_chat"] == {"Claude Code": "/factory:help", "Codex": "$sstack-help", "Cursor": "/sstack-help"}
    assert guide["reference"] == "sstack --help"
    assert not list(tmp_path.iterdir())


def test_help_as_a_project_name_stays_an_operand(tmp_path):
    project = tmp_path / "help"
    project.mkdir()
    result = launch(tmp_path, "--project", "help", "diagnose")
    assert result.returncode == 0
    assert json.loads(result.stdout)["factory"]["installed"] is False
    assert not list(project.iterdir())


def test_legacy_entry_keeps_its_help_and_status(project):
    for args, expected in [(("--help",), b"usage: factory "), (("improve", "--help"), b"usage: factory improve "),
                           (("status",), b"Factory: not set up")]:
        result = subprocess.run([sys.executable, str(CLI), *args], cwd=project, capture_output=True, timeout=20)
        assert result.returncode == 0 and expected in result.stdout


def test_sstack_identifies_itself_before_and_after_setup(project):
    def read(*args):
        result = launch(project, *args)
        assert result.returncode == 0, result.stdout
        return json.loads(result.stdout)

    before = read("status")
    assert before["state"].startswith("sstack: not set up")
    assert "sstack help" in before["line"]
    assert read("diagnose")["factory"]["status"] == before["state"]
    assert not (project / ".factory").exists()
    read("setup", "--portable", "--commit")
    after = read("status")
    assert after["state"].startswith("sstack ")
    assert after["line"].startswith(after["state"]) and "sstack intent append" in after["line"]
    assert read("diagnose")["factory"]["status"] == after["state"]


def test_next_uses_invoked_command_without_rewriting_names_or_evidence(project, cli):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    ticket, session = "factory", "factory verify"
    args = ("begin", ticket, "--session", session, "--lane", "fast", "--ask", "Fix a factory label.")
    started = launch(project, *args)
    assert started.returncode == 0, started.stdout
    result = launch(project, "next", "--session", session)
    assert result.returncode == 0
    view = json.loads(result.stdout)
    assert view["ticket"] == ticket
    assert "sstack verify factory --session 'factory verify'" in view["reason"]
    legacy = cli(project, "next", "--session", session)[1]
    assert "factory verify factory --session 'factory verify'" in legacy["reason"]
    assert {**legacy, "reason": view["reason"]} == view


def test_setup_advice_keeps_the_entry_name_and_stops_before_writing(project, cli):
    begin = ("begin", "build", "--session", "tester", "--ask", "Fix a typo.")
    refused = launch(project, *begin)
    error = json.loads(refused.stdout)["error"]
    assert refused.returncode == 1 and error["code"] == "unhealthy"
    assert "sstack help" in error["message"] and "sstack doctor" in error["message"]
    assert not (project / ".factory").exists()
    assert cli(project, "setup", "--portable")[0] == 0
    refused = launch(project, *begin)
    error = json.loads(refused.stdout)["error"]
    assert refused.returncode == 1 and error["code"] == "setup_uncommitted"
    assert "sstack setup --commit" in error["message"] and "sstack begin" in error["message"]
    assert not (project / ".factory/runs/build.json").exists()
