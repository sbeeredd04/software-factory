# A pytest command that disables the terminal plugin still gets a base run. Before this, the base
# run's PYTEST_ADDOPTS=-rfEp made such a command stop with "unrecognized arguments" (exit 4), so a
# real regression read "fails on the base too". Now a flagged base run that exits with anything but
# 0 or 1 runs again as configured: green there, the change is a regression.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"
VALUE_TEST = "import app\n\n\ndef test_value():\n    assert app.VALUE == 2\n"


def run(root, *args):
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "FACTORY_UNATTENDED", "PYTEST_ADDOPTS")}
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


def write(root, files):
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)


def project(tmp, files, command):
    """A committed project: .gitignore, app.py and the given files; `command` is the test check."""
    root = Path(tmp) / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    write(root, {".gitignore": "__pycache__/\n", "app.py": "VALUE = 1\n", **files})
    for args in (("setup",), ("config", "set-checks", "--test", command), ("setup",)):
        code, data = run(root, *args)
        assert code == 0, data
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def change(root, files):
    """Begin a fast ask, add tests/test_value.py, write the given files, commit and verify."""
    code, data = run(root, "begin", "t7", "--session", "s", "--ask", "Make VALUE two.")
    assert code == 0 and data["lane"] == "fast", data
    write(root, {"tests/test_value.py": VALUE_TEST, **files})
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "feat(app): value two")
    code, data = run(root, "verify", "t7", "--session", "s", "--timeout", "120")
    assert code == 0, (code, data)
    return data


def test_item(data):
    found = [item for item in data["evidence"] if item["check"] == "test"]
    assert len(found) == 1, data["evidence"]
    return found[0]

PRICE = "def price():\n    return %d\n"
PRICE_TEST = "import pricing\n\n\ndef test_price():\n    assert pricing.price() == 10\n"
FILES = {"pricing.py": PRICE % 10, "tests/test_price.py": PRICE_TEST}
# the change really breaks price()
CHANGED = {"app.py": "VALUE = 2\n", "pricing.py": PRICE % 12}

with tempfile.TemporaryDirectory() as tmp:
    root = project(tmp, FILES, f"{sys.executable} -m pytest -p no:cacheprovider -p no:terminal")
    data = change(root, CHANGED)
    test = test_item(data)
    assert test["result"] == "fail", test
    assert test["detail"].startswith("passes on the base, fails on the change"), test
    assert data["verdict"] == "fail", data
print("ok")
