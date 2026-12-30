"""Offline rehearsal. Never execute command strings read from the project map."""

import os
import shutil
import subprocess
import sys

from conftest import REPO

APP = REPO / "tests/fixtures/app_check"
GUIDE = "docs/verification/print.md"
HELPER = "checks/replay.py"


def test_guide_reaches_the_reader_without_enabling_automatic_execution(cli, tmp_path):
    app = shutil.copytree(APP, tmp_path / "shop")

    def feature(*args):
        code, data, _ = cli(app, "feature", *args)
        assert code == 0, data
        return data

    feature("add", "orders", "--title", "Issue", "--status", "shipped", "--file", "orders.py",
            "--writes", "receipt.events", "--test", "python3 -B messages.py")
    feature("add", "print", "--title", "Print", "--status", "shipped", "--file", "desk.py",
            "--reads", "receipt.events")
    feature("update", "print", "--file", "desk.py", "--file", GUIDE, "--file", HELPER)
    selected = feature("affected", "--file", "orders.py")
    assert selected["reasons"]["print"]["via"] == "orders"
    assert selected["skipped"] == [{"feature": "print", "status": "shipped", "tests": 0}]
    assert selected["tests"] == [{"feature": "orders", "command": "python3 -B messages.py"}]
    entry = feature("show", "print")["feature"]
    assert entry["files"] == ["desk.py", GUIDE, HELPER]
    assert all((app / name).is_file() for name in entry["files"])
    assert feature("affected", "--file", GUIDE)["touched"] == ["print"]


def test_replay_preserves_the_first_slip_and_detects_a_duplicate(tmp_path):
    app = shutil.copytree(APP, tmp_path / "shop")
    work = tmp_path / "fixtures"
    work.mkdir()
    source = app / "orders.py"
    original = source.read_text()
    duplicate = original.replace('"duplicate", False', '"duplicate", True')
    expected = "first pass reply 'issued R7\\n' printer 'R7\\n'\n"
    good = "repeat pass reply 'duplicate R7\\n' printer 'R7\\n'\n"
    bad = "repeat fail reply 'duplicate R7\\n' printer 'R7\\nR7\\n'\n"

    def run(script):
        return subprocess.run([sys.executable, "-B", script], cwd=app, capture_output=True,
                              text=True, env={**os.environ, "TMPDIR": str(work)}, timeout=15)

    for revision, code, verdict, last in (("base", original, 0, good),
                                          ("candidate", duplicate, 1, bad),
                                          ("repair", original, 0, good)):
        source.write_text(code)
        messages = run("messages.py")
        assert messages.returncode == 0 and "Ran 2 tests" in messages.stderr, messages
        observed = run(HELPER)
        print(revision, "suite", messages.returncode, "replay", observed.returncode)
        print(observed.stdout, end="")
        assert (observed.returncode, observed.stdout) == (verdict, expected + last), observed.stderr
        assert not list(work.iterdir())
        assert not list(app.glob("*.txt"))
