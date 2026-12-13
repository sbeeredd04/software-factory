# A test that runs pytest itself and checks what it prints is judged like any other test. Before
# this, the base run's pass-listing flag went in PYTEST_ADDOPTS, which the inner pytest inherited:
# the test was red on the base only because of the flag, so a real regression in it read "fails on
# the base too". Now the flag goes on the base command line, where only the outer pytest reads it.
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

PLUGIN = '''def pytest_terminal_summary(terminalreporter):
    passed = len(terminalreporter.stats.get("passed", []))
    terminalreporter.write_line(%r %% passed)
'''
PLUGIN_TEST = '''import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_summary_line(tmp_path):
    (tmp_path / "test_sample.py").write_text("def test_ok():\\n    pass\\n")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "checkcount", str(tmp_path)],
        capture_output=True, text=True, cwd=tmp_path, env={**os.environ, "PYTHONPATH": str(ROOT)},
    )
    assert proc.returncode == 0, proc.stdout
    assert proc.stdout.splitlines()[-2] == "checkcount: 1 checked", proc.stdout
'''
LEGACY = "def test_legacy():\n    assert False, 'red before the change'\n"
FILES = {"checkcount.py": PLUGIN % "checkcount: %d checked", "tests/test_plugin.py": PLUGIN_TEST,
         "tests/test_legacy.py": LEGACY}
# the change really breaks the plugin's summary line
CHANGED = {"app.py": "VALUE = 2\n", "checkcount.py": PLUGIN % "checkcount: checked %d tests"}

with tempfile.TemporaryDirectory() as tmp:
    root = project(tmp, FILES, f"{sys.executable} -m pytest -q -p no:cacheprovider")
    data = change(root, CHANGED)
    test = test_item(data)
    assert test["result"] == "fail", test
    assert "passes on the base, fails on the change: tests/test_plugin.py::test_summary_line" in test["detail"], test
    assert data["verdict"] == "fail", data
print("ok")
