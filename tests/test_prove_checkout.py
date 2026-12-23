"""Planted breaks run in the checkout when it holds HEAD, inside a journal that always restores (H45)."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import PLUGIN, run_cli
from dynrepos import commit, make_repo
from factory_cli import fair_base, planted
from factory_cli.common import Context

PYTEST = "python3 -m pytest -q -p no:cacheprovider"
CALC = "def add(a, b):\n    return a + b\n"
TEST = "from pkg.calc import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n"


def src_layout(root: Path) -> Path:
    """A src layout whose tests import the checkout's src by absolute path, as an editable install does."""
    files = {"pyproject.toml": "[project]\nname = \"pkg\"\nversion = \"0.1.0\"\n",
             ".gitignore": "src/pkg/_version.py\n",
             "src/pkg/__init__.py": "from pkg._version import VERSION\n",
             "src/pkg/calc.py": CALC, "tests/test_calc.py": TEST}
    make_repo(root, files)
    (root / "src" / "pkg" / "_version.py").write_text("VERSION = '0.1.0'\n")  # generated, ignored
    (root / "tests" / "conftest.py").write_text(f"import sys\nsys.path.insert(0, {str(root / 'src')!r})\n")
    commit(root)
    return root


def status(root: Path) -> str:
    return subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True, check=True).stdout


def ctx_for(root: Path) -> Context:
    return Context(project=root, plugin_root=Path("."))


def test_a_src_layout_with_an_ignored_generated_file_is_proven_in_the_checkout(tmp_path):
    root = src_layout(tmp_path / "src")
    code, data, raw = run_cli(root, "profile", "prove", "--test", PYTEST)
    assert code == 0, raw
    recipe = data["recipe"]
    found = recipe["commands"][0]["break"]
    assert recipe["proven_in"] == "checkout" and recipe["commands"][0]["status"] == "proven", recipe
    assert (found["seen_failing"], found["killed_by"]) == (True, "src/pkg/calc.py:2 return"), found
    assert (root / "src" / "pkg" / "calc.py").read_text() == CALC and status(root) == ""
    assert not fair_base.journal_dir(ctx_for(root)).exists()


def test_setup_and_an_editable_install_leave_the_checkout_clean_enough_to_prove_in_place(tmp_path):
    root = src_layout(tmp_path / "setup")
    assert run_cli(root, "setup")[0] == 0  # leaves .claude/settings.json untracked
    (root / ".venv" / "bin").mkdir(parents=True)
    (root / ".venv" / "bin" / "python").write_text("")
    (root / "src" / "pkg.egg-info").mkdir()
    (root / "src" / "pkg.egg-info" / "PKG-INFO").write_text("Name: pkg\n")
    code, data, raw = run_cli(root, "profile", "prove", "--test", PYTEST)
    assert code == 0, raw
    assert data["recipe"]["proven_in"] == "checkout" and data["recipe"]["commands"][0]["break"]["seen_failing"], data


def test_a_restored_mutant_is_newer_than_its_build(tmp_path):
    root = src_layout(tmp_path / "mtime")
    calc = root / "src" / "pkg" / "calc.py"
    os.utime(calc, (1_000_000, 1_000_000))
    assert run_cli(root, "profile", "prove", "--test", PYTEST)[0] == 0
    assert calc.stat().st_mtime > 1_000_000 and calc.read_text() == CALC


def test_a_dirty_checkout_is_proven_in_a_scratch_worktree_and_left_alone(tmp_path):
    root = src_layout(tmp_path / "dirty")
    (root / "notes.txt").write_text("draft\n")
    code, data, raw = run_cli(root, "profile", "prove", "--test", PYTEST)
    assert code == 0, raw
    assert data["recipe"]["proven_in"] == "scratch"
    assert status(root) == "?? notes.txt\n"


def mutant_in(root: Path) -> dict:
    return {"file": "src/pkg/calc.py", "line": 2, "operator": "return", "after": "    return None"}


@pytest.mark.parametrize("raised", [RuntimeError("boom"), "SIGTERM"])
def test_an_error_or_sigterm_during_a_mutant_restores_the_file(tmp_path, monkeypatch, raised):
    root = src_layout(tmp_path / "err")
    ctx = ctx_for(root)

    def fail(*_args, **_kwargs):
        assert "return None" in (root / "src" / "pkg" / "calc.py").read_text()
        if raised == "SIGTERM":
            os.kill(os.getpid(), signal.SIGTERM)
        raise raised

    monkeypatch.setattr(planted, "run_shell", fail)
    window = lambda paths: fair_base.journaled(ctx, "profile prove", "HEAD", paths)  # noqa: E731
    expected = fair_base.Interrupted if raised == "SIGTERM" else RuntimeError
    with pytest.raises(expected):
        planted._run_mutant(root, mutant_in(root), PYTEST, 30, {}, window)
    assert (root / "src" / "pkg" / "calc.py").read_text() == CALC
    assert not fair_base.journal_dir(ctx).exists()


KILLED_PROVE = """
import os, sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from factory_cli import fair_base, planted
from factory_cli.common import Context
root = Path(sys.argv[2])
ctx = Context(project=root, plugin_root=Path(sys.argv[1]))
window = lambda paths: fair_base.journaled(ctx, "profile prove", "HEAD", paths)
planted.run_shell = lambda *args: os._exit(9)  # a SIGKILL while the planted break is in the checkout
if len(sys.argv) > 3:
    planted.run_patch(root, Path(sys.argv[3]).read_text(), "true", 30, {}, window)
mutant = {"file": "src/pkg/calc.py", "line": 2, "operator": "return", "after": "    return None"}
planted._run_mutant(root, mutant, "true", 30, {}, window)
"""


def killed_prove(root: Path, *patch: str) -> None:
    proc = subprocess.run([sys.executable, "-c", KILLED_PROVE, str(PLUGIN), str(root), *patch], capture_output=True)
    assert proc.returncode == 9 and (root / "src" / "pkg" / "calc.py").read_text() != CALC, proc.stderr


def test_a_mutant_left_by_a_killed_prove_is_restored_by_the_next_prove(tmp_path):
    root = src_layout(tmp_path / "killed")
    killed_prove(root)
    code, data, raw = run_cli(root, "profile", "prove", "--test", PYTEST)
    assert code == 0, raw
    assert (root / "src" / "pkg" / "calc.py").read_text() == CALC and status(root) == ""
    assert data["recipe"]["proven_in"] == "checkout" and data["recipe"]["commands"][0]["break"]["seen_failing"] is True


def test_a_break_patch_left_by_a_killed_prove_is_taken_out_and_a_newer_edit_stays(tmp_path):
    root = src_layout(tmp_path / "newer")
    (root / "src" / "pkg" / "calc.py").chmod(0o755)
    commit(root)
    patch = tmp_path / "break.patch"
    patch.write_text("--- a/src/pkg/calc.py\n+++ b/src/pkg/calc.py\n@@ -1,2 +1,2 @@\n def add(a, b):\n-    return a + b\n+    return a - b\n")
    killed_prove(root, str(patch))
    fair_base.recover(ctx_for(root))
    assert (root / "src" / "pkg" / "calc.py").read_text() == CALC and status(root) == ""
    killed_prove(root, str(patch))
    (root / "src" / "pkg" / "calc.py").write_text(CALC + "\n\nNEWER = 1\n")
    assert fair_base.recover(ctx_for(root))["kept"] == ["src/pkg/calc.py"]
    assert (root / "src" / "pkg" / "calc.py").read_text().endswith("NEWER = 1\n")


def test_a_break_patch_is_applied_in_the_checkout_and_restored(tmp_path):
    root = src_layout(tmp_path / "patch")
    (root / "src" / "pkg" / "calc.py").write_text("def add(a, b):\n    return a - b\n")
    patch = subprocess.run(["git", "diff"], cwd=root, capture_output=True, text=True, check=True).stdout
    subprocess.run(["git", "checkout", "--", "src/pkg/calc.py"], cwd=root, check=True)
    (tmp_path / "break.patch").write_text(patch)
    code, data, raw = run_cli(root, "profile", "prove", "--test", PYTEST, "--break", str(tmp_path / "break.patch"))
    assert code == 0, raw
    found = data["recipe"]["commands"][0]["break"]
    assert (found["seen_failing"], found["how"]) == (True, "break patch"), found
    assert (root / "src" / "pkg" / "calc.py").read_text() == CALC and status(root) == ""
