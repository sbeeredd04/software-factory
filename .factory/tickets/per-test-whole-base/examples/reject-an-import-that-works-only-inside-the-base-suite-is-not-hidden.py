# A test whose import works only inside the whole suite is judged by the base suite, not alone.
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


PATH_HOOK = (
    "import sys\nfrom pathlib import Path\n\n"
    "sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'src'))\n\n\n"
    "def test_a():\n    pass\n"
)

with tempfile.TemporaryDirectory() as tmp:
    root = project(tmp, {
        "src/lib.py": "def f():\n    return 1\n",
        "tests/test_a.py": PATH_HOOK,
        "tests/test_b.py": "from lib import f\n\n\ndef test_f():\n    assert f() == 1\n",
        "tests/test_legacy.py": LEGACY,
    })
    data = change(root, {"app.py": "VALUE = 2\n", "src/lib.py": "def f():\n    return 2\n"})
    item = test_item(data)
    assert item["result"] == "fail", item
    assert "passes on the base, fails on the change" in item["detail"], item
    assert "tests/test_b.py::test_f" in item["detail"], item
    assert item["command"] == PYTEST, item
    assert data["verdict"] == "fail", data
print("ok")
