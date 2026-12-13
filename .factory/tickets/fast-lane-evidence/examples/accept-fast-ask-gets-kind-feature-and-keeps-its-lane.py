# A new fast ask is stored as kind feature, and begin again stays on the fast lane.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"
APP_TEST = (
    "import pathlib, sys\n"
    "sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))\n"
    "import app\n"
    "raise SystemExit(0 if app.VALUE in {want} else 1)\n"
)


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


def project(tmp):
    """A committed project with app.VALUE = 1 and the test command python3 tests/test_app.py."""
    root = Path(tmp) / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "app.py").write_text("VALUE = 1\n")
    code, data = run(root, "setup")
    assert code == 0, data
    code, data = run(root, "config", "set-checks", "--test", "python3 tests/test_app.py")
    assert code == 0, data
    code, data = run(root, "setup")
    assert code == 0, data
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def change(root, want, value):
    """Begin a fast ask, add tests/test_app.py accepting want, set VALUE, commit both."""
    code, data = run(root, "begin", "t2", "--session", "s", "--ask", "Make VALUE two.")
    assert code == 0 and data["lane"] == "fast", data
    (root / "tests").mkdir()
    (root / "tests" / "test_app.py").write_text(APP_TEST.format(want=want))
    (root / "app.py").write_text(f"VALUE = {value}\n")
    git(root, "add", "app.py", "tests/test_app.py")
    git(root, "commit", "-q", "-m", "feat(app): value two")
    code, data = run(root, "verify", "t2", "--session", "s", "--timeout", "60")
    assert code == 0, (code, data)
    return data, {item["check"]: item for item in data["evidence"]}


with tempfile.TemporaryDirectory() as tmp:
    root = project(tmp)
    code, data = run(root, "begin", "t2", "--session", "s", "--ask", "Make VALUE two.")
    assert code == 0 and data["lane"] == "fast", data
    code, meta = run(root, "ticket", "show", "t2")
    assert code == 0 and meta["kind"] == "feature", meta
    code, data = run(root, "begin", "t2", "--session", "s", "--ask", "Make VALUE two, please.")
    assert code == 0, data
    assert (data["lane"], data["phase"]) == ("fast", "build"), data
print("ok")
