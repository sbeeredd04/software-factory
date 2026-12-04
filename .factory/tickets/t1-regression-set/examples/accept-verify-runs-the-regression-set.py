# factory verify on a new ticket also runs every other shipped ticket's cases.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"


def run(project, *args):
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "FACTORY_UNATTENDED")}
    proc = subprocess.run([sys.executable, str(CLI), "--project", str(project), *args],
                          capture_output=True, text=True, env=env, cwd=project)
    out = proc.stdout.strip()
    try:
        data = json.loads(out) if out else None
    except ValueError:
        data = {"raw": out}
    return proc.returncode, data


def git(project, *args):
    subprocess.run(["git", *args], cwd=project, capture_output=True, text=True, check=True)


def project(tmp):
    root = Path(tmp) / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "README.md").write_text("test\n")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "init")
    for name in ("tickets", "runs", "intent"):
        (root / ".factory" / name).mkdir(parents=True, exist_ok=True)
    return root


def ticket(root, tid, cases, phase):
    """A frozen ticket with the given example files; phase None means no run record."""
    folder = root / ".factory" / "tickets" / tid / "examples"
    folder.mkdir(parents=True)
    for name, body in cases.items():
        (folder / name).write_text(body)
    (folder / "NO_REJECT.md").write_text("No input to refuse.\n")
    code, data = run(root, "freeze", tid)
    assert code == 0, data
    if phase is not None:
        record = {"schema": 1, "ticket": tid, "phase": phase, "history": []}
        (root / ".factory" / "runs" / f"{tid}.json").write_text(json.dumps(record))
    return folder

NEW = "t2"
DISCRIMINATING = "# run: sh .factory/tickets/t2/examples/accept-value.sh\ngrep -qx new value.txt\n"


def gate(shipped_body):
    with tempfile.TemporaryDirectory() as tmp:
        root = project(tmp)
        code, data = run(root, "setup")
        assert code == 0, data
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "factory setup")
        code, data = run(root, "begin", NEW, "--session", "s", "--ask", "Fix the value.", "--lane", "fast")
        assert code == 0, data
        ticket(root, "a", {"accept-shipped.sh": shipped_body}, "done")
        new = root / ".factory" / "tickets" / NEW / "examples"
        new.mkdir(parents=True)
        (new / "accept-value.sh").write_text(DISCRIMINATING)
        (new / "NO_REJECT.md").write_text("No input to refuse.\n")
        code, data = run(root, "freeze", NEW)
        assert code == 0, data
        (root / "value.txt").write_text("new\n")
        code, data = run(root, "verify", NEW, "--session", "s", "--timeout", "30")
        assert code == 0, (code, data)
        return data


red = gate("exit 1\n")
items = {item["check"]: item["result"] for item in red["evidence"]}
assert red["verdict"] == "fail", red
assert items.get("regress a/examples/accept-shipped.sh") == "fail", items
green = gate("exit 0\n")
items = {item["check"]: item["result"] for item in green["evidence"]}
assert green["verdict"] == "pass", green
assert items.get("regress a/examples/accept-shipped.sh") == "pass", items
print("ok")
