# verify's verdict, phase, attempts and failing check are on the second line of its raw output.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"
VALUE_TEST = "import app\n\n\ndef test_value():\n    assert app.VALUE == 2\n"


def run(root, *args):
    """Return the exit code and the raw stdout, the text an agent reads."""
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "FACTORY_UNATTENDED")}
    proc = subprocess.run([sys.executable, str(CLI), "--project", str(root), *args],
                          capture_output=True, text=True, env=env, cwd=root)
    return proc.returncode, proc.stdout


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)


def project(tmp, test_commands):
    """A committed project: app.py and the given configured test commands."""
    root = Path(tmp) / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / ".gitignore").write_text("__pycache__/\n")
    (root / "app.py").write_text("VALUE = 1\nOTHER = 1\n")
    (root / "tests").mkdir()
    (root / "tests" / "test_other.py").write_text("import app\n\n\ndef test_other():\n    assert app.OTHER == 1\n")
    checks = [arg for command in test_commands for arg in ("--test", command)]
    for args in (("setup",), ("config", "set-checks", *checks), ("setup",)):
        code, out = run(root, *args)
        assert code == 0, out
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def change(root, files):
    """Begin a fast ask, write the files, commit, verify. Return verify's raw stdout lines."""
    code, out = run(root, "begin", "t4", "--session", "s", "--ask", "Make VALUE two.")
    assert code == 0 and json.loads(out)["lane"] == "fast", out
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "feat(app): value two")
    code, out = run(root, "verify", "t4", "--session", "s", "--timeout", "120")
    assert code == 0, (code, out)
    return out.splitlines()


PYTEST = f"{sys.executable} -m pytest -q -p no:cacheprovider"

with tempfile.TemporaryDirectory() as tmp:
    lines = change(project(tmp, [PYTEST]), {
        "tests/test_value.py": VALUE_TEST,
        "app.py": "VALUE = 2\nOTHER = 2\n",
    })
    brief = lines[1]
    assert brief.startswith('  "brief": "verdict fail, phase build, tier low'), lines[:3]
    assert "1 of 3" in brief, brief
    assert "passes on the base" in brief, brief
    assert "only after a change" in brief, brief
print("ok")
