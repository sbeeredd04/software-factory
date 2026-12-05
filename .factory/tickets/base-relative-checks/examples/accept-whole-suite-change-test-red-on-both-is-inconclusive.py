# A change test that can only run the whole suite is inconclusive, not a fail, when it fails on both sides.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"
PYTEST = f"{sys.executable} -m pytest -q -p no:cacheprovider"
VALUE_TEST = "import app\n\n\ndef test_value():\n    assert app.VALUE == 2\n"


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


def project(tmp, test_command, files):
    """A committed project: app.py, the given files, and one configured test command."""
    root = Path(tmp) / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / ".gitignore").write_text("__pycache__/\n")
    (root / "app.py").write_text("VALUE = 1\nOTHER = 1\n")
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    for args in (("setup",), ("config", "set-checks", "--test", test_command), ("setup",)):
        code, data = run(root, *args)
        assert code == 0, data
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def change(root, app_text):
    """Begin a fast ask, add tests/test_value.py, rewrite app.py, commit, verify."""
    code, data = run(root, "begin", "t4", "--session", "s", "--ask", "Make VALUE two.")
    assert code == 0 and data["lane"] == "fast", data
    (root / "tests" / "test_value.py").write_text(VALUE_TEST)
    (root / "app.py").write_text(app_text)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "feat(app): value two")
    code, data = run(root, "verify", "t4", "--session", "s", "--timeout", "120")
    assert code == 0, (code, data)
    return data


def items(data, check):
    return [item for item in data["evidence"] if item["check"] == check]


SUITE = "sh run_tests.sh"
FILES = {
    "run_tests.sh": "set -e\nfor t in tests/test_*.py; do python3 -m pytest -q -p no:cacheprovider \"$t\"; done\n",
    "tests/test_legacy.py": "def test_legacy():\n    assert False, 'red before the change'\n",
}

with tempfile.TemporaryDirectory() as tmp:
    data = change(project(tmp, SUITE, FILES), "VALUE = 2\nOTHER = 1\n")
    changed = items(data, "change-test")
    assert [(item["command"], item["result"]) for item in changed] == [(SUITE, "inconclusive")], changed
    assert data["verdict"] == "fail", data
    assert [item["result"] for item in items(data, "discriminate")] == ["fail"], data["evidence"]
print("ok")
