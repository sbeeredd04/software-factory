"""A base window that was killed, and one that changes what kind of thing a path is (docs/ARCHITECTURE.md AD-9, Fair base).

After a SIGKILL the journal puts the change back. Somebody may have worked on by then, and that work is never overwritten.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import PLUGIN, git
from factory_cli import fair_base
from test_fair_base import SESSION, TICKET, changed_project, ctx_for, kill_inside_the_window, snapshot
from test_findings import CHECK, reviewed, verified
from test_land import finish, integration, land, start
from test_regress import shipped


def test_an_edit_saved_while_the_base_side_is_in_the_tree_is_kept_beside_the_change(project: Path):
    """The change goes back, since the checks that follow run on it. An edit saved in those seconds was gone without a
    word; now it is a file that the message names."""
    base = changed_project(project)
    with fair_base.reverted(ctx_for(project), TICKET, base, fair_base.plan(project, base, True)):
        (project / "app.py").write_text("VALUE = 1\nMORE = 1\n")
        (project / "gone.py").unlink()  # the base side had it, the change does not: nothing to keep
    found = fair_base.kept.pop()
    assert (project / "app.py").read_text() == "VALUE = 2\n" and (found["kept"], found["instead"]) == ([], ["app.py"])
    assert (project / "new_module.py").read_text() == "NEW = 1\n" and not (project / "gone.py").exists()
    assert (project / found["saved"] / "app.py").read_text() == "VALUE = 1\nMORE = 1\n"
    assert f"put back app.py, different after a base run: a test wrote there, or somebody saved an edit, which is kept in {found['saved']}" == fair_base.told(found)


def test_a_file_from_an_earlier_run_goes_back_whatever_the_base_run_left_there(project: Path):
    """A report that every test run writes is no newer work, though the base run wrote it again."""
    base = changed_project(project)
    (project / "report.txt").write_text("from the change side\n")
    with fair_base.journaled(ctx_for(project), TICKET, base, ["app.py", "report.txt"], {"report.txt"}):
        (project / "report.txt").write_text("from the base side\n")
    assert (project / "report.txt").read_text() == "from the change side\n" and not fair_base.kept


def test_an_edit_made_after_the_kill_stays_and_the_older_copy_is_set_aside(project: Path):
    base = changed_project(project)
    kill_inside_the_window(project, base)
    (project / "app.py").write_text("VALUE = 2\nMORE = 1\n")
    found = fair_base.recover(ctx_for(project))
    assert (project / "app.py").read_text() == "VALUE = 2\nMORE = 1\n"
    assert found["kept"] == ["app.py"] and "app.py" not in found["restored"]
    assert (project / found["aside"] / "app.py").read_text() == "VALUE = 2\n"
    assert (project / "new_module.py").read_text() == "NEW = 1\n" and not (project / "gone.py").exists()


def test_a_file_deleted_after_the_kill_does_not_come_back(project: Path):
    base = changed_project(project)
    kill_inside_the_window(project, base)
    (project / "app.py").unlink()
    found = fair_base.recover(ctx_for(project))
    assert not (project / "app.py").exists() and found["kept"] == ["app.py"]
    assert (project / found["aside"] / "app.py").read_text() == "VALUE = 2\n"


def test_what_somebody_already_put_back_is_left_alone(project: Path):
    base = changed_project(project)
    before = snapshot(project)
    kill_inside_the_window(project, base)
    (project / "app.py").write_text("VALUE = 2\n")
    found = fair_base.recover(ctx_for(project))
    assert "app.py" not in found["restored"] and found["kept"] == [] and found["aside"] is None
    assert snapshot(project) == before


def test_the_copies_of_one_branch_do_not_go_into_another(project: Path):
    base = changed_project(project)
    kill_inside_the_window(project, base)
    git(project, "switch", "-q", "-c", "other")
    found = fair_base.recover(ctx_for(project))
    assert found["restored"] == [] and (project / "app.py").read_text() == "VALUE = 1\n"
    assert (project / found["aside"] / "app.py").read_text() == "VALUE = 2\n"
    assert (project / found["aside"] / "pkg" / "deep.py").read_text() == "DEEP = 1\n"


KILLED_AT = """
import os, sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from factory_cli import fair_base
from factory_cli.common import Context
project, left, replace = Path(sys.argv[2]), int(sys.argv[4]), os.replace
def counted(*args):
    global left
    replace(*args)
    left -= 1
    if left == 0:
        os._exit(9)
os.replace = counted
ctx = Context(project=project, plugin_root=Path(sys.argv[1]))
with fair_base.reverted(ctx, "t1", sys.argv[3], fair_base.plan(project, sys.argv[3], keep_tests=False)):
    pass
"""


def test_a_kill_at_any_moment_of_the_window_loses_nothing(project: Path):
    base = changed_project(project)
    (project / "README.md").chmod(0o755)
    before = snapshot(project)
    for step in range(1, 30):
        proc = subprocess.run([sys.executable, "-c", KILLED_AT, str(PLUGIN), str(project), base, str(step)], capture_output=True)
        fair_base.recover(ctx_for(project))
        assert snapshot(project) == before, step
        if proc.returncode == 0:
            break
        assert proc.returncode == 9, proc.stderr
    assert step > 5


KINDS = {
    "folder": lambda conf: (conf.mkdir(), (conf / "app.ini").write_text("in a folder\n")),
    "file": lambda conf: conf.write_text("a file\n"),
    "link": lambda conf: conf.symlink_to("shared"),
}


def replaced(project: Path, before: str, after: str) -> str:
    """A base commit in which conf is of one kind, then an uncommitted change that makes it another."""
    (project / "shared").mkdir()
    (project / "shared" / "app.ini").write_text("shared\n")
    (project / ".gitignore").write_text(".factory/\n*.tmp\n")
    KINDS[before](project / "conf")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "base")
    git(project, "rm", "-rq", "--cached", "conf")
    subprocess.run(["rm", "-r", str(project / "conf")], check=True)
    git(project, "reset", "-q")
    KINDS[after](project / "conf")
    return git(project, "rev-parse", "HEAD")


@pytest.mark.parametrize("after", KINDS)
@pytest.mark.parametrize("before", KINDS)
def test_a_path_that_changes_its_kind_is_the_old_one_in_the_window_and_the_new_one_after(project: Path, before: str, after: str):
    if before == after:
        return
    base = replaced(project, before, after)
    ctx, change = ctx_for(project), snapshot(project)
    with fair_base.reverted(ctx, TICKET, base, fair_base.plan(project, base, keep_tests=False)):
        assert git(project, "status", "--porcelain", "--untracked-files=all") == ""  # exactly the base
    assert snapshot(project) == change


@pytest.mark.parametrize("before, after", [("file", "folder"), ("folder", "link"), ("link", "folder")])
def test_a_path_that_changed_its_kind_comes_back_after_a_kill(project: Path, before: str, after: str):
    base = replaced(project, before, after)
    change = snapshot(project)
    kill_inside_the_window(project, base)
    assert snapshot(project) != change
    fair_base.recover(ctx_for(project))
    assert snapshot(project) == change


def test_ignored_files_of_a_folder_that_replaced_a_file_come_back_too(project: Path):
    base = replaced(project, "file", "folder")
    (project / "conf" / "cache.tmp").write_text("built\n")
    with fair_base.reverted(ctx_for(project), TICKET, base, fair_base.plan(project, base, keep_tests=False)):
        assert (project / "conf").read_text() == "a file\n"
    assert (project / "conf" / "cache.tmp").read_text() == "built\n"
    assert (project / "conf" / "app.ini").read_text() == "in a folder\n"


def test_a_file_that_appeared_where_the_change_has_no_folder_stays_in_a_window_that_ended_too(project: Path):
    base = replaced(project, "folder", "file")
    with fair_base.reverted(ctx_for(project), TICKET, base, fair_base.plan(project, base, keep_tests=False)):
        (project / "conf" / "out.txt").write_text("written while the base side was in the tree\n")
    found = fair_base.kept.pop()
    assert (project / "conf" / "out.txt").is_file() and found["kept"] == ["conf"]
    assert (project / found["aside"] / "conf").read_text() == "a file\n"


def test_a_newer_file_in_place_of_the_changes_folder_stays(project: Path):
    base = replaced(project, "file", "folder")
    kill_inside_the_window(project, base)
    (project / "conf").write_text("newer\n")
    found = fair_base.recover(ctx_for(project))
    assert (project / "conf").read_text() == "newer\n"
    assert (project / found["aside"] / "conf" / "app.ini").read_text() == "in a folder\n"


def test_a_repository_of_its_own_is_never_reverted(project: Path):
    base = replaced(project, "file", "folder")
    git(project / "conf", "init", "-q")
    change = snapshot(project)
    with fair_base.reverted(ctx_for(project), TICKET, base, fair_base.plan(project, base, keep_tests=False)):
        assert (project / "conf" / ".git").is_dir()
    assert snapshot(project) == change


def test_verify_names_what_a_recovery_put_back_and_what_it_kept(cli, project: Path):
    (project / "app.py").write_text("VALUE = 1\n")
    (project / "other.py").write_text("OTHER = 1\n")
    assert cli(project, "setup")[0] == 0
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "base")
    assert cli(project, "begin", TICKET, "--session", SESSION, "--ask", "Make VALUE two.")[0] == 0
    base = git(project, "rev-parse", "HEAD")
    (project / "app.py").write_text("VALUE = 2\n")
    (project / "other.py").write_text("OTHER = 2\n")
    kill_inside_the_window(project, base)
    (project / "app.py").write_text("VALUE = 2\nMORE = 1\n")
    code, data, _ = cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "30")
    assert code == 0, data
    said = next(entry["detail"] for entry in data["evidence"] if entry["check"] == "base-revert")
    assert "restored 1 file " in said and "kept app.py" in said and ".factory/cache/set-aside-" in said
    assert (project / "app.py").read_text() == "VALUE = 2\nMORE = 1\n"
    assert (project / "other.py").read_text() == "OTHER = 2\n"


def test_repair_names_what_it_put_back_and_what_it_kept(cli, project: Path):
    assert cli(project, "setup")[0] == 0
    kill_inside_the_window(project, changed_project(project))
    (project / "app.py").write_text("VALUE = 3\n")
    code, data, _ = cli(project, "repair")
    said = {fault["code"]: fault["message"] for fault in data["repaired"]}["base_revert_pending"]
    assert "restored 4 files " in said and "kept app.py" in said, data
    assert (project / "app.py").read_text() == "VALUE = 3\n"


def test_a_finding_is_judged_on_the_change_after_a_kill(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    kill_inside_the_window(lane, git(lane, "rev-parse", "HEAD"))
    assert reviewed(cli, lane, CHECK)["statuses"] == ["blocking"]


def test_a_verified_lane_lands_after_a_kill(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "test -s value.txt")
    base = git(lane, "rev-parse", "HEAD")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    kill_inside_the_window(lane, base)
    code, data = land(cli, lane, "t1")
    assert code == 0 and data["landed"], data


def test_shipped_examples_run_on_the_change_after_a_kill(cli, project: Path):
    base = changed_project(project)
    shipped(cli, project, "t0", "test -f new_module.py\n")
    kill_inside_the_window(project, base)
    code, data, _ = cli(project, "regress")
    assert (code, data["cases"]) == (0, 1), data


def test_an_example_is_frozen_against_the_whole_base_after_a_kill(cli, project: Path):
    base = changed_project(project)
    folder = project / ".factory" / "tickets" / TICKET / "examples"
    folder.mkdir()
    (folder / "accept-a.sh").write_text("# run: test -f new_module.py\n")
    (folder / "NO_REJECT.md").write_text("Nothing is refused.\n")
    kill_inside_the_window(project, base)
    code, data, _ = cli(project, "freeze", TICKET)
    assert code == 0, data
    assert (project / "new_module.py").is_file()


@pytest.mark.parametrize("access", [0o600, 0o640, 0o644])
def test_reverted_files_keep_local_access_when_somebody_restores_the_bytes(project: Path, access: int):
    base = changed_project(project)
    code = project / "app.py"
    code.chmod(access)
    before = snapshot(project)
    kill_inside_the_window(project, base)
    assert code.read_text() == "VALUE = 1\n" and code.stat().st_mode & 0o777 == access
    code.write_text("VALUE = 2\n")
    result = fair_base.recover(ctx_for(project))
    assert "app.py" not in result["restored"] and snapshot(project) == before


@pytest.mark.parametrize("access", [0o600, 0o200, 0o000])
def test_recovery_preserves_a_private_mode_set_after_the_kill(project: Path, access: int):
    base = changed_project(project)
    code = project / "app.py"
    code.chmod(0o644)
    kill_inside_the_window(project, base)
    code.chmod(access)
    result = fair_base.recover(ctx_for(project))
    assert "app.py" in result["kept"] and code.stat().st_mode & 0o777 == access
    assert (project / "new_module.py").read_text() == "NEW = 1\n"
    assert (project / result["aside"] / "app.py").read_text() == "VALUE = 2\n"


@pytest.mark.parametrize("mode", [0o600, 0o744])
def test_planted_journal_recognizes_the_mode_actually_written(project: Path, mode: int):
    from factory_cli import planted

    code = project / "app.py"
    code.write_text("original")
    code.chmod(0o644)
    ctx = ctx_for(project)
    with fair_base.journaled(ctx, TICKET, "HEAD", ["app.py"]) as journal:
        code.write_text("broken")
        code.chmod(mode)
        planted._note(journal, code, "app.py", code.read_bytes())
        assert fair_base._holds(project, "app.py", journal[0] / fair_base._WROTE)
    assert code.read_text() == "original" and code.stat().st_mode & 0o777 == 0o644


@pytest.mark.parametrize(("mode", "mask"), [(0o600, 0o022), (0o644, 0o077)])
def test_a_checkout_patch_stays_private_and_has_one_restore(project: Path, mode: int, mask: int, monkeypatch):
    from factory_cli import planted

    code = project / "app.py"
    code.write_text("original\n")
    code.chmod(mode)
    patch = "--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-original\n+broken\n"
    observed = []

    def check(*_args):
        observed.append((code.read_text(), code.stat().st_mode & 0o777))
        return {"code": 0}

    def window(paths):
        return fair_base.journaled(ctx_for(project), TICKET, "HEAD", paths)

    monkeypatch.setattr(fair_base, "kept", [])
    monkeypatch.setattr(planted, "run_shell", check)
    old_mask = os.umask(mask)
    try:
        assert planted.run_patch(project, patch, "true", 30, {}, window) == {"code": 0}
    finally:
        os.umask(old_mask)
    assert observed == [("broken\n", 0o600)]
    assert code.read_text() == "original\n" and code.stat().st_mode & 0o777 == mode
    assert not fair_base.kept


def test_saving_during_a_checkout_mutation_keeps_the_edit_in_the_journal(project: Path, monkeypatch):
    from factory_cli import planted

    code = project / "app.py"
    code.write_text("original\n")

    def edit(*_args):
        assert code.read_text() == "broken\n"
        code.write_text("concurrent edit\n")
        return {"code": 0}

    def window(paths):
        return fair_base.journaled(ctx_for(project), TICKET, "HEAD", paths)

    monkeypatch.setattr(fair_base, "kept", [])
    monkeypatch.setattr(planted, "run_shell", edit)
    change = {"file": "app.py", "line": 1, "after": "broken"}
    planted._run_mutant(project, change, "true", 30, {}, window)
    assert code.read_text() == "original\n"
    assert fair_base.kept and fair_base.kept[0]["instead"] == ["app.py"]
    assert (project / fair_base.kept[0]["saved"] / "app.py").read_text() == "concurrent edit\n"


@pytest.mark.parametrize("target", ["renamed", "new/renamed", "source/renamed", "existing/renamed"])
def test_a_checkout_rename_restores_the_source_and_only_removes_new_folders(project: Path, monkeypatch, target: str):
    from factory_cli import planted

    (project / "existing").mkdir()
    source = project / "source"
    source.write_text("original\n")
    source.chmod(0o600)
    patch = f"diff --git a/source b/{target}\nsimilarity index 100%\nrename from source\nrename to {target}\n"

    def check(*_args):
        assert (project / target).read_text() == "original\n"
        return {"code": 0}

    def window(paths):
        return fair_base.journaled(ctx_for(project), TICKET, "HEAD", paths)

    monkeypatch.setattr(fair_base, "kept", [])
    monkeypatch.setattr(planted, "run_shell", check)
    assert planted.run_patch(project, patch, "true", 30, {}, window) == {"code": 0}
    assert source.read_text() == "original\n" and source.stat().st_mode & 0o777 == 0o600
    assert (project / "existing").is_dir() and not (project / "new").exists()
    assert not (project / target).exists() and not fair_base.kept


@pytest.mark.parametrize("absolute", [False, True])
def test_checkout_patch_can_temporarily_replace_a_directory_link(project: Path, monkeypatch, absolute: bool):
    from factory_cli import planted

    real = project / "existing"
    real.mkdir()
    (real / "child").write_text("untouched\n")
    link = project / "shortcut"
    target = str(real) if absolute else real.name
    link.symlink_to(target)
    patch = ("diff --git a/shortcut b/shortcut\ndeleted file mode 120000\n--- a/shortcut\n+++ /dev/null\n"
             f"@@ -1 +0,0 @@\n-{target}\n\\ No newline at end of file\n"
             "diff --git a/shortcut/child b/shortcut/child\nnew file mode 100644\n--- /dev/null\n"
             "+++ b/shortcut/child\n@@ -0,0 +1 @@\n+temporary\n")

    def check(*_args):
        assert (link / "child").read_text() == "temporary\n"
        return {"code": 0}

    def window(paths):
        return fair_base.journaled(ctx_for(project), TICKET, "HEAD", paths)

    monkeypatch.setattr(fair_base, "kept", [])
    monkeypatch.setattr(planted, "run_shell", check)
    assert planted.run_patch(project, patch, "true", 30, {}, window) == {"code": 0}
    assert (real / "child").read_text() == "untouched\n"
    assert link.is_symlink() and os.readlink(link) == target and not fair_base.kept


def test_interrupted_review_replay_restores_the_replacement_and_keeps_new_work(project):
    script = """
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from factory_cli import fair_base
from factory_cli.common import Context
ctx = Context(project=Path.cwd(), plugin_root=Path(sys.argv[1]))
with fair_base.reverted(ctx, "item", None, [], retained={"probe.py": "original", "helper.py": "captured"}):
    os._exit(9)
"""
    target = project / "probe.py"
    target.write_text("replacement")
    target.chmod(0o640)
    git(project, "add", "probe.py")
    staged = git(project, "ls-files", "--stage", "probe.py")
    proc = subprocess.run([sys.executable, "-c", script, str(PLUGIN)], cwd=project, capture_output=True)
    assert proc.returncode == 9 and target.read_text() == "original", proc.stderr
    helper = project / "helper.py"
    assert helper.read_text() == "captured"
    helper.write_text("new work")
    result = fair_base.recover(ctx_for(project))
    assert result["restored"] == ["probe.py"] and result["kept"] == ["helper.py"]
    assert target.read_text() == "replacement" and target.stat().st_mode & 0o777 == 0o640
    assert helper.read_text() == "new work" and git(project, "ls-files", "--stage", "probe.py") == staged
