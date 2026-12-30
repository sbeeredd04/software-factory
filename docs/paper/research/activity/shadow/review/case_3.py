import os
import json
import runpy
import subprocess
from pathlib import Path

def test_new_owner_reusing_label_is_a_different_observation_context(tmp_path, monkeypatch):
    path = Path("scripts/observe_progress.py")
    if not path.is_file():
        return
    tool = runpy.run_path(str(path.resolve()))
    cli = Path("plugins/factory/bin/factory").resolve()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    def command(*args):
        return subprocess.check_output(args, cwd=tmp_path, text=True).strip()
    (tmp_path / "file").write_text("baseline")
    command("git", "init", "-q", "-b", "main")
    command("git", "add", "file")
    command("git", "-c", "user.name=bench", "-c", "user.email=bench", "commit", "-qm", "Start")
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "host-a")
    command(cli, "setup")
    command(cli, "setup", "--commit")
    command(cli, "begin", "demo", "--session", "worker", "--lane", "fast", "--ask", "Change file.")
    before = tool["observe"](tmp_path, "demo", "Change file", ["file"])
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T02:00:00Z")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "host-b")
    claim = json.loads(command(cli, "run", "claim", "demo", "--session", "worker"))
    assert claim["taken_over"] is True
    (tmp_path / "file").write_text("changed by replacement")
    after = tool["observe"](tmp_path, "demo", "Change file", ["file"])
    assert tool["compare"](before, after)["signal"] == "unknown"
