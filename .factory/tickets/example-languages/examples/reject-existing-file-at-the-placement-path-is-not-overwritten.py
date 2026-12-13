# A file already at the // at: path is never overwritten; the example is not judged as passing.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"
# A runner that, like go test or jest, only finds checks inside the package tree (pkg/).
RUNNER = (
    "ls pkg/*.check >/dev/null 2>&1 || { echo 'no checks found'; exit 5; }\n"
    "got=$(python3 -c 'import app; print(app.VALUE)')\n"
    "for f in pkg/*.check; do\n"
    "  want=$(sed -n 's/^expect VALUE //p' \"$f\")\n"
    "  [ \"$want\" = \"$got\" ] || { echo \"$f wants $want, got $got\"; exit 1; }\n"
    "done\n"
)
EXAMPLE = "// run: sh run.sh\n// at: pkg/value.check\nexpect VALUE 2\n"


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


def project(tmp, extra=None):
    """A committed project with app.VALUE == 1, the runner, and a frozen ticket t whose example is EXAMPLE."""
    root = Path(tmp) / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / ".gitignore").write_text("__pycache__/\n")
    (root / "app.py").write_text("VALUE = 1\n")
    (root / "run.sh").write_text(RUNNER)
    for rel, text in (extra or {}).items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    code, data = run(root, "setup")
    assert code == 0, data
    folder = root / ".factory" / "tickets" / "t"
    (folder / "examples").mkdir(parents=True)
    (folder / "ticket.md").write_text("---\nkind: feature\n---\n\nVALUE becomes two.\n\nlane: full\n")
    (folder / "examples" / "accept-value.check").write_text(EXAMPLE)
    (folder / "examples" / "NO_REJECT.md").write_text("No input to refuse.\n")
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


def frozen_item(data):
    items = [e for e in data["evidence"] if e["check"].endswith("examples/accept-value.check")]
    assert len(items) == 1, data["evidence"]
    return items[0]

with tempfile.TemporaryDirectory() as tmp:
    root = project(tmp, {"pkg/value.check": "expect VALUE 2\n# owned by the project\n"})
    data = verify(root, {"app.py": "VALUE = 2\n"})
    item = frozen_item(data)
    assert item["result"] in ("error", "fail"), item
    assert "exists" in item["detail"], item
    assert (root / "pkg" / "value.check").read_text() == "expect VALUE 2\n# owned by the project\n"
print("ok")
