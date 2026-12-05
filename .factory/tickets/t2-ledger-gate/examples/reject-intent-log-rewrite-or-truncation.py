# Rewriting or truncating the intent log is refused; it must begin with the base bytes.
import json
import os
import shutil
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
    return subprocess.run(["git", *args], cwd=project, capture_output=True, text=True, check=True).stdout.strip()


def project(tmp):
    root = Path(tmp) / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "README.md").write_text("test\n")
    for name in ("tickets", "runs", "intent"):
        (root / ".factory" / name).mkdir(parents=True, exist_ok=True)
    (root / ".factory" / "intent" / "log.jsonl").write_text('{"id": "I1", "text": "first"}\n')
    return root


def ticket(root, tid, phase):
    """A frozen ticket with two example files; phase None means no run record."""
    folder = root / ".factory" / "tickets" / tid / "examples"
    folder.mkdir(parents=True)
    (folder / "accept-one.sh").write_text("exit 0\n")
    (folder / "reject-two.sh").write_text("exit 1\n")
    code, data = run(root, "freeze", tid)
    assert code == 0, ("freeze failed", code, data)
    if phase is not None:
        record = {"schema": 1, "ticket": tid, "phase": phase, "history": []}
        (root / ".factory" / "runs" / f"{tid}.json").write_text(json.dumps(record))
    return folder


def commit(root):
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "base")
    return git(root, "rev-parse", "HEAD")


def problems_for(data, ticket=None, path_part=""):
    found = data.get("problems") or [] if isinstance(data, dict) else []
    return [p for p in found
            if (ticket is None or p.get("ticket") == ticket) and path_part in str(p.get("path"))
            and isinstance(p.get("reason"), str) and p["reason"]]


def refused(code, data, ticket, path_part):
    assert code == 1, ("expected exit 1", code, data)
    assert isinstance(data, dict) and data.get("ok") is False, data
    assert problems_for(data, ticket, path_part), ("no problem naming", ticket, path_part, data)


def check(tmp, label, mutate):
    where = Path(tmp) / label
    where.mkdir()
    root = project(where)
    log = root / ".factory" / "intent" / "log.jsonl"
    log.write_text('{"id": "I1", "text": "first"}\n{"id": "I2", "text": "second"}\n')
    ticket(root, "a", "done")
    commit(root)
    log.write_text(mutate(log.read_text()))
    code, data = run(root, "ledger-check", "--base", "main")
    assert code == 1, (label, code, data)
    assert isinstance(data, dict) and data.get("ok") is False, (label, data)
    assert problems_for(data, None, "intent/log.jsonl"), (label, data)


with tempfile.TemporaryDirectory() as tmp:
    check(tmp, "truncate", lambda text: text.splitlines(keepends=True)[0])
    check(tmp, "rewrite", lambda text: text.replace("first", "FIRST") + '{"id": "I3"}\n')
    check(tmp, "emptied", lambda text: "")
print("ok")
