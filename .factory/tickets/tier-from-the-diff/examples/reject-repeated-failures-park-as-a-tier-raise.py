# Repeated failures park on the spent attempt budget, never as a diff that raised the tier.
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path.cwd() / "plugins" / "factory" / "bin" / "factory"
FAILING_TEST = (
    "import pathlib, sys\n"
    "sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))\n"
    "import app\n"
    "raise SystemExit(0 if app.VALUE == 3 else 1)\n"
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


def failing_change(root, extra_lines=0):
    """Begin a fast ask and commit a change whose new test fails on the change."""
    code, data = run(root, "begin", "t3", "--session", "s", "--ask", "Make VALUE two.")
    assert code == 0 and data["lane"] == "fast", data
    (root / "tests").mkdir()
    (root / "tests" / "test_app.py").write_text(FAILING_TEST)
    (root / "app.py").write_text("VALUE = 2\n")
    paths = ["app.py", "tests/test_app.py"]
    if extra_lines:
        (root / "table.py").write_text("".join(f"ROW_{i} = {i}\n" for i in range(extra_lines)))
        paths.append("table.py")
    git(root, "add", *paths)
    git(root, "commit", "-q", "-m", "feat(app): value two")


def verify(root):
    code, data = run(root, "verify", "t3", "--session", "s", "--timeout", "60")
    assert code == 0, (code, data)
    return data


def record(root):
    return json.loads((root / ".factory" / "runs" / "t3.json").read_text())


def failure_raised_tier(root):
    return [e for e in record(root)["history"]
            if e["event"] == "tier" and "a check failed" in e["detail"].get("reasons", [])]


with tempfile.TemporaryDirectory() as tmp:
    root = project(tmp)
    failing_change(root)
    results = [verify(root) for _ in range(4)]
    assert [r["verdict"] for r in results] == ["fail"] * 4, results
    assert results[-1]["phase"] == "parked", results[-1]
    rec = record(root)
    assert rec["tier"] == "low", rec
    assert "budget of 3 attempts is spent" in rec["question"], rec["question"]
    assert "raised this run to tier high" not in rec["question"], rec["question"]
    assert not failure_raised_tier(root), failure_raised_tier(root)
print("ok")
