"""The fair base (docs/ARCHITECTURE.md AD-9): the base side runs in the project, then the change comes back."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from conftest import CLI, PLUGIN, git
from factory_cli import fair_base, verify_scope
from factory_cli.common import Context, FactoryError

TICKET, SESSION = "t1", "s"


def ctx_for(project: Path) -> Context:
    return Context(project=project, plugin_root=PLUGIN)


def snapshot(project: Path) -> dict[str, tuple[bytes, int] | str]:
    """Every file outside .git: bytes and mode (or a symlink's target), plus git status."""
    seen: dict[str, tuple[bytes, int] | str] = {}
    for path in sorted(project.rglob("*")):
        rel = path.relative_to(project).as_posix()
        if rel.startswith(".git/") or rel == ".git" or path.is_dir() and not path.is_symlink():
            continue
        seen[rel] = f"-> {os.readlink(path)}" if path.is_symlink() else (path.read_bytes(), path.stat().st_mode & 0o777)
    seen["<status>"] = git(project, "status", "--porcelain", "--untracked-files=all")
    return seen


def changed_project(project: Path) -> str:
    """A base commit, then an uncommitted change: edits, a new file, a deletion, a test, a mode."""
    (project / "app.py").write_text("VALUE = 1\n")
    (project / "gone.py").write_text("OLD = 1\n")
    (project / "tool.sh").write_text("echo base\n")
    (project / "tests").mkdir()
    (project / "tests" / "test_app.py").write_text("def test_app():\n    pass\n")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "base")
    base = git(project, "rev-parse", "HEAD")
    (project / "app.py").write_text("VALUE = 2\n")
    (project / "new_module.py").write_text("NEW = 1\n")
    (project / "gone.py").unlink()
    (project / "tool.sh").write_text("echo change\n")
    (project / "tool.sh").chmod(0o755)
    (project / "pkg").mkdir()
    (project / "pkg" / "deep.py").write_text("DEEP = 1\n")
    (project / "tests" / "test_app.py").write_text("def test_app():\n    assert True\n")
    (project / "tests" / "test_new.py").write_text("def test_new():\n    pass\n")
    (project / ".factory" / "tickets" / TICKET).mkdir(parents=True)
    (project / ".factory" / "tickets" / TICKET / "note.md").write_text("kept\n")
    return base


def test_the_window_puts_non_test_files_back_and_keeps_tests_and_factory_state(project: Path):
    base = changed_project(project)
    ctx, before = ctx_for(project), snapshot(project)
    paths = fair_base.plan(project, base, keep_tests=True)
    assert paths == ["app.py", "gone.py", "new_module.py", "pkg/deep.py", "tool.sh"]
    with fair_base.reverted(ctx, TICKET, base, paths):
        assert (project / "app.py").read_text() == "VALUE = 1\n"
        assert (project / "gone.py").read_text() == "OLD = 1\n"
        assert not (project / "new_module.py").exists() and not (project / "pkg").exists()
        assert (project / "tool.sh").stat().st_mode & 0o777 == 0o644
        assert (project / "tests" / "test_new.py").exists()
        assert "assert True" in (project / "tests" / "test_app.py").read_text()
        assert (project / ".factory" / "tickets" / TICKET / "note.md").exists()
        assert (fair_base.journal_dir(ctx) / fair_base.MANIFEST).is_file()
    assert snapshot(project) == before
    assert not fair_base.journal_dir(ctx).exists()


def test_the_base_side_holds_a_file_as_a_checkout_writes_it(project: Path):
    """End of lines and filters apply. With the raw blob a test that passes on the base branch is red on the base side,
    and earns a pass that shows nothing about the change."""
    (project / ".gitattributes").write_text("*.bat text eol=crlf\n")
    (project / "run.bat").write_bytes(b"echo one\r\n")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "base")
    (project / "run.bat").write_bytes(b"echo two\r\n")
    with fair_base.reverted(ctx_for(project), TICKET, "HEAD", ["run.bat"]):
        assert (project / "run.bat").read_bytes() == b"echo one\r\n"
    assert (project / "run.bat").read_bytes() == b"echo two\r\n"


def test_a_clean_window_puts_the_tests_back_too(project: Path):
    base = changed_project(project)
    ctx, before = ctx_for(project), snapshot(project)
    with fair_base.reverted(ctx, TICKET, base, fair_base.plan(project, base, keep_tests=False)):
        assert not (project / "tests" / "test_new.py").exists()
        assert (project / "tests" / "test_app.py").read_text() == "def test_app():\n    pass\n"
    assert snapshot(project) == before


def test_an_error_inside_the_window_still_restores_the_change(project: Path):
    base = changed_project(project)
    ctx, before = ctx_for(project), snapshot(project)
    with pytest.raises(RuntimeError):
        with fair_base.reverted(ctx, TICKET, base, fair_base.plan(project, base, True)):
            raise RuntimeError("boom")
    assert snapshot(project) == before


@pytest.mark.parametrize("sig, raised", [(signal.SIGINT, KeyboardInterrupt), (signal.SIGTERM, fair_base.Interrupted)])
def test_a_signal_during_the_restore_waits_until_the_change_is_back(project: Path, monkeypatch, sig, raised):
    base = changed_project(project)
    ctx, before = ctx_for(project), snapshot(project)
    restore = fair_base._put_back

    def signalled_restore(*args):
        os.kill(os.getpid(), sig)
        time.sleep(0.1)  # the handler runs here, mid-restore
        return restore(*args)

    monkeypatch.setattr(fair_base, "_put_back", signalled_restore)
    with pytest.raises(raised):
        with fair_base.reverted(ctx, TICKET, base, fair_base.plan(project, base, True)):
            pass
    assert snapshot(project) == before and fair_base.pending(ctx) is None


def test_a_window_inside_a_window_is_refused_and_the_outer_one_restores(project: Path):
    base = changed_project(project)
    ctx, before = ctx_for(project), snapshot(project)
    paths = fair_base.plan(project, base, True)
    with pytest.raises(FactoryError) as caught:
        with fair_base.reverted(ctx, TICKET, base, paths):
            with fair_base.reverted(ctx, TICKET, base, paths):
                pass
    assert caught.value.code == "base_revert_nested"
    assert snapshot(project) == before


KILLED = """
import os, sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from factory_cli import fair_base
from factory_cli.common import Context
project = Path(sys.argv[2])
ctx = Context(project=project, plugin_root=Path(sys.argv[1]))
paths = fair_base.plan(project, sys.argv[3], keep_tests=True)
with fair_base.reverted(ctx, "t1", sys.argv[3], paths):
    os._exit(9)  # no finally, no handler: the journal is all that is left
"""


def kill_inside_the_window(project: Path, base: str) -> None:
    proc = subprocess.run([sys.executable, "-c", KILLED, str(PLUGIN), str(project), base], capture_output=True)
    assert proc.returncode == 9, proc.stderr


def test_a_killed_window_leaves_a_journal_that_recover_restores(project: Path):
    base = changed_project(project)
    ctx, before = ctx_for(project), snapshot(project)
    kill_inside_the_window(project, base)
    assert (project / "app.py").read_text() == "VALUE = 1\n"
    restored = fair_base.recover(ctx)
    assert restored is not None and "app.py" in restored["restored"]
    assert snapshot(project) == before and fair_base.pending(ctx) is None


def test_a_journal_of_a_live_process_is_not_touched(project: Path):
    base = changed_project(project)
    ctx = ctx_for(project)
    kill_inside_the_window(project, base)
    manifest_path = fair_base.journal_dir(ctx) / fair_base.MANIFEST
    manifest = json.loads(manifest_path.read_text())
    manifest_path.write_text(json.dumps({**manifest, "pid": os.getppid()}))
    with pytest.raises(FactoryError) as caught:
        fair_base.recover(ctx)
    assert caught.value.code == "base_revert_busy"
    assert (project / "app.py").read_text() == "VALUE = 1\n"


def test_doctor_reports_a_left_journal_and_repair_restores_it(cli, project: Path):
    assert cli(project, "setup")[0] == 0
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "setup")
    base = changed_project(project)
    before = snapshot(project)
    kill_inside_the_window(project, base)
    _code, data, _ = cli(project, "doctor")
    assert "base_revert_pending" in {fault["code"] for fault in data["faults"]}
    code, data, _ = cli(project, "repair")
    assert code == 0, data
    assert "base_revert_pending" in {fault["code"] for fault in data["repaired"]}
    assert snapshot(project) == before


def test_the_base_side_does_not_read_the_change_bytecode(project: Path):
    """Same size, same mtime: without its own pycache prefix the base would import the change's .pyc."""
    (project / "mod.py").write_text("V = 1\n")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "base")
    base = git(project, "rev-parse", "HEAD")
    (project / "mod.py").write_text("V = 2\n")
    stamp = (project / "mod.py").stat().st_mtime
    read = [sys.executable, "-c", "import mod; print(mod.V)"]
    assert subprocess.run(read, cwd=project, capture_output=True, text=True).stdout.strip() == "2"
    ctx = ctx_for(project)
    with fair_base.reverted(ctx, TICKET, base, ["mod.py"]):
        os.utime(project / "mod.py", (stamp, stamp))
        plain = subprocess.run(read, cwd=project, capture_output=True, text=True).stdout.strip()
        fair = subprocess.run(read, cwd=project, capture_output=True, text=True, env=fair_base.base_env(ctx)).stdout.strip()
    assert (plain, fair) == ("2", "1")


def test_a_restored_file_is_newer_than_anything_built_inside_the_window(project: Path):
    """cargo and make rebuild by mtime: a restore that put back the old mtime would keep the window's build."""
    (project / "mod.py").write_text("V = 1\n")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "base")
    base = git(project, "rev-parse", "HEAD")
    (project / "mod.py").write_text("V = 2\n")
    os.utime(project / "mod.py", (1_000_000, 1_000_000))
    with fair_base.reverted(ctx_for(project), TICKET, base, ["mod.py"]):
        built = time.time()
    assert (project / "mod.py").read_text() == "V = 2\n"
    assert (project / "mod.py").stat().st_mtime >= built - 1


SLOW_BASE_TEST = (
    "import os\nimport sys\nimport time\n\nsys.path.insert(0, os.getcwd())\nimport app\n"
    "\nif app.VALUE == 1:\n    time.sleep(60)\nassert app.VALUE == 2\n"
)


def test_sigterm_to_verify_during_a_base_run_restores_the_change_and_stops_the_command(cli, project: Path):
    (project / ".gitignore").write_text("__pycache__/\n")
    (project / "app.py").write_text("VALUE = 1\n")
    for args in (("setup",), ("config", "set-checks", "--test", "python3 tests/test_value.py"), ("setup",)):
        assert cli(project, *args)[0] == 0
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "base")
    assert cli(project, "begin", TICKET, "--session", SESSION, "--ask", "Make VALUE two.")[0] == 0
    (project / "tests").mkdir()
    (project / "tests" / "test_value.py").write_text(SLOW_BASE_TEST)
    (project / "app.py").write_text("VALUE = 2\n")
    before = snapshot(project)
    env = {**os.environ, "FACTORY_NOW": "2026-01-01T00:00:00Z"}
    env.pop("CLAUDE_PROJECT_DIR", None)
    proc = subprocess.Popen(
        [sys.executable, str(CLI), "--project", str(project), "verify", TICKET, "--session", SESSION],
        cwd=project, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    ctx = ctx_for(project)
    deadline = time.monotonic() + 30
    while fair_base.pending(ctx) is None and time.monotonic() < deadline:
        time.sleep(0.05)
    assert fair_base.pending(ctx) is not None, "the base window never opened"
    time.sleep(0.5)
    proc.send_signal(signal.SIGTERM)
    proc.communicate(timeout=30)
    after = snapshot(project)
    after.pop(".factory/runs/t1.json", None), before.pop(".factory/runs/t1.json", None)
    assert after == before and fair_base.pending(ctx) is None
    sleepers = subprocess.run(["pgrep", "-f", str(project / "tests" / "test_value.py")], capture_output=True, text=True)
    assert sleepers.stdout.strip() == ""


def test_related_python_tests_are_found_by_name_and_by_import(tmp_path: Path):
    files = {
        "tests/test_billing.py": "def test_x():\n    pass\n",
        "tests/test_report.py": "from shop.billing import total\n",
        "tests/test_cart.py": "import shop.pkg\n",
        "tests/test_other.py": "billing = 1\n",
        "tests/data/billing.json": "{}",
    }
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text)
    stems = verify_scope._stems(["shop/billing.py", "shop/pkg/__init__.py", "README.md"])
    assert stems == {"billing", "pkg"}
    found = verify_scope.python_related(tmp_path, sorted(files), stems, exclude={"tests/test_billing.py"})
    assert found == ["tests/test_cart.py", "tests/test_report.py"]


def test_a_test_file_is_parsed_only_when_its_text_holds_a_changed_name(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Every Python test file of the repository was parsed at each verify: seconds, where there are thousands of them."""
    files = {"tests/test_report.py": "from shop.billing import (\n    total,\n)\n", "tests/test_cart.py": "import shop.cart\n",
             "tests/test_till.py": "from shop import till\n"}
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text)
    parsed, parse = [], verify_scope._python_imports
    monkeypatch.setattr(verify_scope, "_python_imports", lambda text: parsed.append(text) or parse(text))
    assert verify_scope.python_related(tmp_path, sorted(files), {"billing"}, set()) == ["tests/test_report.py"]
    assert verify_scope._ends(tmp_path / "tests/test_till.py", {"till"}, {"billing"}) == set()
    assert parsed == [files["tests/test_report.py"]]


def test_go_packages_are_the_folders_of_changed_non_test_files():
    paths = ["main.go", "a/x.go", "a/y.go", "a/x_test.go", "b/only_test.go", "c/notes.md"]
    assert verify_scope.go_packages(paths) == ["./", "./a"]
