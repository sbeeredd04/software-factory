"""Freezing still means frozen: past intake, the examples and the lock of a frozen ticket are refused. Moved from the fast-lane-examples ticket: it passes on the base by design."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "plugins" / "factory" / "bin" / "factory"


def run(root, *args, stdin=None):
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "FACTORY_UNATTENDED")}
    proc = subprocess.run([sys.executable, str(CLI), "--project", str(root), *args],
                          capture_output=True, text=True, env=env, cwd=root, input=stdin)
    out = proc.stdout.strip()
    try:
        data = json.loads(out) if out else None
    except ValueError:
        data = {"raw": out}
    return proc.returncode, data


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)


def project(tmp):
    root = Path(tmp) / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "app.py").write_text("VALUE = 1\n")
    code, data = run(root, "setup")
    assert code == 0, data
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def denied(root, rel):
    """True when the guard refuses a Write to rel."""
    payload = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Write",
                          "tool_input": {"file_path": str(root / rel)}, "cwd": str(root)})
    code, data = run(root, "guard", stdin=payload)
    assert code == 0, data
    return bool(data) and "deny" in json.dumps(data)

EXAMPLE = ".factory/tickets/t/examples/accept-value.sh"


def test_frozen_ticket_past_intake_still_refuses_edits():
    with tempfile.TemporaryDirectory() as tmp:
        root = project(tmp)
        folder = root / ".factory" / "tickets" / "t" / "examples"
        folder.mkdir(parents=True)
        (folder.parent / "ticket.md").write_text("---\nkind: feature\n---\n\nVALUE becomes two.\n\nlane: full\n")
        (folder / "accept-value.sh").write_text("python3 -c 'import app, sys; sys.exit(app.VALUE != 2)'\n")
        (folder / "NO_REJECT.md").write_text("No input to refuse.\n")
        code, data = run(root, "freeze", "t")
        assert code == 0, data
        code, data = run(root, "begin", "t", "--session", "s", "--ask", "VALUE becomes two")
        assert code == 0 and data["phase"] == "plan", data
        assert denied(root, EXAMPLE)
        assert denied(root, ".factory/tickets/t/examples/accept-new.sh")
        assert denied(root, ".factory/tickets/t/examples.lock")
