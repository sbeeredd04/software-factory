# When no frozen example can run, verify still fails each one instead of returning no evidence.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"
RUNNABLE = "#!/bin/sh\n# run: sh {path}\npython3 -c 'import app, sys; sys.exit(0 if app.VALUE == 2 else 1)'\n"


def run(root, *args):
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "FACTORY_UNATTENDED")}
    proc = subprocess.run([sys.executable, str(CLI), "--project", str(root), *args],
                          capture_output=True, text=True, env=env, cwd=root)
    out = proc.stdout.strip()
    try:
        data = json.loads(out) if out else None
    except ValueError:
        data = {"raw": out}
    return proc.returncode, data


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)


def project(tmp, examples):
    """A committed project with app.VALUE == 1 and a frozen ticket t holding the given examples."""
    root = Path(tmp) / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / ".gitignore").write_text("__pycache__/\n")
    (root / "app.py").write_text("VALUE = 1\n")
    code, data = run(root, "setup")
    assert code == 0, data
    folder = root / ".factory" / "tickets" / "t" / "examples"
    folder.mkdir(parents=True)
    (folder.parent / "ticket.md").write_text("---\nkind: feature\n---\n\nVALUE becomes two.\n\nlane: full\n")
    for name, text in examples.items():
        rel = f".factory/tickets/t/examples/{name}"
        (folder / name).write_text(text.replace("{path}", rel))
    code, data = run(root, "freeze", "t")
    assert code == 0, data
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def verify(root, files):
    """Begin the full-lane run, write the files, commit, verify; return the verify JSON."""
    code, data = run(root, "begin", "t", "--session", "s", "--ask", "VALUE becomes two.", "--lane", "full")
    assert code == 0, data
    code, data = run(root, "run", "advance", "t", "build", "--session", "s", "--detail", "edit")
    assert code == 0, data
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "feat(app): value two")
    code, data = run(root, "verify", "t", "--session", "s", "--timeout", "60")
    return data


def items_for(data, name):
    return [e for e in data["evidence"] if e["check"].endswith("examples/" + name)]


with tempfile.TemporaryDirectory() as tmp:
    root = project(tmp, {
        "accept-value_test.go.txt": "package app_test\n\nfunc TestValue(t *testing.T) {}\n",
        "accept_more_test.go.txt": "package app_test\n\nfunc TestValue(t *testing.T) {}\n",
        "reject-zero_test.go.txt": "package app_test\n\nfunc TestValue(t *testing.T) {}\n",
    })
    test = (
        "import sys\nfrom pathlib import Path\n\nsys.path.insert(0, str(Path(__file__).resolve().parent.parent))\n"
        "import app  # noqa: E402\n\nassert app.VALUE == 2\n"
    )
    data = verify(root, {"app.py": "VALUE = 2\n", "tests/test_value.py": test})
    for name in ("accept-value_test.go.txt", "accept_more_test.go.txt", "reject-zero_test.go.txt"):
        items = items_for(data, name)
        assert len(items) == 1 and items[0]["result"] == "fail", (name, data["evidence"])
    assert data["verdict"] == "fail", data
print("ok")
