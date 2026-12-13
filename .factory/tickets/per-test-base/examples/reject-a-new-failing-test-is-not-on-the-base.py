# A failing test the change adds to an existing file is not on the base: a fail, not hidden.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"
PYTEST = f"{sys.executable} -m pytest -q -p no:cacheprovider"
VALUE_TEST = "import app\n\n\ndef test_value():\n    assert app.VALUE == 2\n"
LEGACY = "def test_legacy():\n    assert False, 'red before the change'\n"


def run(root, *args, extra=None):
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "FACTORY_UNATTENDED")}
    env.update(extra or {})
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


def project(tmp, files):
    """A committed project: app.py, the given files, and the pytest suite as the test check."""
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
    for args in (("setup",), ("config", "set-checks", "--test", PYTEST), ("setup",)):
        code, data = run(root, *args)
        assert code == 0, data
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def change(root, app_text, files=None, extra=None):
    """Begin a fast ask, add tests/test_value.py and the given files, rewrite app.py, verify."""
    code, data = run(root, "begin", "t5", "--session", "s", "--ask", "Make VALUE two.")
    assert code == 0 and data["lane"] == "fast", data
    (root / "tests" / "test_value.py").write_text(VALUE_TEST)
    for rel, text in (files or {}).items():
        (root / rel).write_text(text)
    (root / "app.py").write_text(app_text)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "feat(app): value two")
    code, data = run(root, "verify", "t5", "--session", "s", "--timeout", "120", extra=extra)
    assert code == 0, (code, data)
    return data


def items(data, check):
    return [item for item in data["evidence"] if item["check"] == check]


OTHER_TEST = "import app\n\n\ndef test_other():\n    assert app.OTHER == 1\n"
NEW_TEST = OTHER_TEST + "\n\ndef test_new():\n    assert app.VALUE == 3\n"

with tempfile.TemporaryDirectory() as tmp:
    root = project(tmp, {"tests/test_legacy.py": LEGACY, "tests/test_other.py": OTHER_TEST})
    data = change(root, "VALUE = 2\nOTHER = 1\n", files={"tests/test_other.py": NEW_TEST})
    test = items(data, "test")
    assert [item["result"] for item in test] == ["fail"], test
    assert "not on the base" in test[0]["detail"], test
    assert "tests/test_other.py::test_new" in test[0]["detail"], test
    assert data["verdict"] == "fail", data
print("ok")
