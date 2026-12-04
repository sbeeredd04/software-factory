# A shipped ticket whose examples changed after freeze is refused before anything runs.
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

with tempfile.TemporaryDirectory() as tmp:
    root = project(tmp)
    marker = Path(tmp) / "ran"
    folder = ticket(root, "a", {"accept-one.sh": f"touch {marker}\nexit 0\n"}, "done")
    (folder / "accept-one.sh").write_text(f"touch {marker}\nexit 0\n# weakened\n")
    code, data = run(root, "regress")
    assert code == 1, (code, data)
    assert data["error"]["code"] == "mismatch", data
    assert "a" in data["error"]["message"], data
    assert not marker.exists(), "a case ran despite the lock mismatch"
print("ok")
