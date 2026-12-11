# A tracked file whose name is not UTF-8 does not crash verify when both sides are red.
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


def project(tmp, files):
    """A committed project: .gitignore, app.py and the given files; the pytest suite is the test check."""
    root = Path(tmp) / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    files = {".gitignore": "__pycache__/\n", "app.py": "VALUE = 1\n", **files}
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    for args in (("setup",), ("config", "set-checks", "--test", PYTEST), ("setup",)):
        code, data = run(root, *args)
        assert code == 0, data
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def change(root, files):
    """Begin a fast ask, add tests/test_value.py, write the given files, commit and verify."""
    code, data = run(root, "begin", "t7", "--session", "s", "--ask", "Make VALUE two.")
    assert code == 0 and data["lane"] == "fast", data
    files = {"tests/test_value.py": VALUE_TEST, **files}
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "feat(app): value two")
    code, data = run(root, "verify", "t7", "--session", "s", "--timeout", "120")
    assert code == 0, (code, data)
    return data


def test_item(data):
    found = [item for item in data["evidence"] if item["check"] == "test"]
    assert len(found) == 1, data["evidence"]
    return found[0]



NAME = b"notes-\xff.txt"


def change_with_raw_name(root):
    """Begin, make VALUE two, track a file whose name is not UTF-8 (index only), commit, verify."""
    code, data = run(root, "begin", "t7", "--session", "s", "--ask", "Make VALUE two.")
    assert code == 0 and data["lane"] == "fast", data
    (root / "app.py").write_text("VALUE = 2\n")
    (root / "tests").mkdir(exist_ok=True)
    (root / "tests" / "test_value.py").write_text(VALUE_TEST)
    git(root, "add", "-A")
    blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=root, input=b"notes\n",
                          capture_output=True, check=True).stdout.strip()
    subprocess.run([b"git", b"update-index", b"--add", b"--cacheinfo", b"100644," + blob + b"," + NAME],
                   cwd=root, capture_output=True, check=True)
    subprocess.run([b"git", b"update-index", b"--skip-worktree", NAME], cwd=root, capture_output=True, check=True)
    git(root, "commit", "-q", "-m", "feat(app): value two")
    code, data = run(root, "verify", "t7", "--session", "s", "--timeout", "120")
    assert code == 0, (code, data)
    return data


with tempfile.TemporaryDirectory() as tmp:
    root = project(tmp, {"tests/test_legacy.py": LEGACY})
    data = change_with_raw_name(root)
    item = test_item(data)
    assert item["result"] == "inconclusive", item
    assert "fails on the base too" in item["detail"], item
    assert data["verdict"] == "pass" and data["inconclusive"] == [f"test: {PYTEST}"], data
print("ok")
