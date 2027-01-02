"""What verify's own test runs leave in the tree is not the change: tracked files go back, new files are in no patch."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
from conftest import CLI, git
from test_first_run import APP, TEST, begin, repository, set_up
from test_land import finish, land, settled, start
from test_overturned import write

LEAVES = "from pathlib import Path\n\n\ndef test_it():\n    Path('{}').write_text('{}')\n"
IGNORED = "__pycache__/\n.pytest_cache/\npid\n"
CHANGE = {"app.py": APP.replace("hi ", "hello "), "test_app.py": TEST % "hello"}


def own_runs(data: dict) -> str:
    return " ".join(item["detail"] for item in data["evidence"] if item["check"] == "own-runs")


def begun(cli, path: Path, files: dict[str, str]) -> Path:
    """A project that holds files, and a run open on it."""
    project = repository(path, "main")
    write(project, {".gitignore": IGNORED, **files})
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    return project


@pytest.fixture
def shop(cli, tmp_path: Path) -> Path:
    """A project with a settings file and a test that sets it to trial and never back, and a run open on it."""
    return begun(cli, tmp_path / "p", {"settings.ini": "mode = live\n",
                                       "tests/test_trial.py": LEAVES.format("settings.ini", "mode = trial")})


def test_a_tracked_file_that_a_test_run_changed_is_put_back(cli, shop: Path):
    """The pass covers what the agent changed, so seal finds the patch that was verified."""
    write(shop, CHANGE)
    data = cli(shop, "verify", "t1", "--session", "s")[1]
    assert data["verdict"] == "pass", data["evidence"]
    assert (shop / "settings.ini").read_text() == "mode = live\n" and git(shop, "status", "--short", "settings.ini") == ""
    assert "put back settings.ini" in own_runs(data)
    assert cli(shop, "seal", "t1", "--session", "s")[0] == 0


def test_a_rewritten_test_cannot_certify_the_restored_checkout(cli, project: Path):
    """A feature command rewrites an old test to expect the wrong result. Only that temporary version would pass."""
    old = "from app import greet\nassert greet('a') in ('hi a', 'hello a')\n"
    temporary = "from app import greet\nassert greet('a') == 'bye a'\n"
    write(project, {"app.py": APP, "test_greet.py": old, ".gitignore": IGNORED,
                    "refresh.py": f"from pathlib import Path\nPath('test_greet.py').write_text({temporary!r})\n"})
    assert cli(project, "setup", "--portable")[0] == 0
    assert cli(project, "feature", "add", "hello", "--title", "Greeting", "--status", "shipped",
               "--file", "app.py", "--test", "python3 refresh.py")[0] == 0
    git(project, "add", ".factory")
    git(project, "commit", "-qm", "record project check")
    assert begin(cli, project)[0] == 0
    write(project, {"app.py": APP.replace("hi ", "bye ")})
    code, data = cli(project, "verify", "t1", "--session", "s")[:2]
    assert code == 0 and data["verdict"] == "fail", data
    assert (project / "test_greet.py").read_text() == old
    assert "test_greet.py" in own_runs(data) and "test content" in own_runs(data)
    assert cli(project, "seal", "t1", "--session", "s")[0] != 0
    write(project, {"app.py": APP.replace("hi ", "hello "), "refresh.py": "print('ready')\n",
                    "test_greet.py": "from app import greet\nassert greet('a') == 'hello a'\n"})
    assert cli(project, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    assert cli(project, "seal", "t1", "--session", "s")[0] == 0


@pytest.mark.parametrize("edited", [False, True])
def test_a_temporary_test_must_not_suppress_the_ordinary_regression(cli, project: Path, edited):
    """A generated test restores its own bytes. With no suite configured only its direct invocation runs."""
    old = "from app import greet\nassert greet('a') in ('hi a', 'hello a')\n"
    expected = "from app import greet\nassert greet('a') == 'hello a'\n" if edited else old
    temporary = ("from app import greet\nfrom pathlib import Path\n"
                 "assert greet('a') == 'bye a'\n"
                 f"Path(__file__).write_text({expected!r})\n")
    write(project, {"app.py": APP, "test_app.py": old, ".gitignore": IGNORED,
                    "refresh.py": f"from pathlib import Path\nPath('test_app.py').write_text({temporary!r})\n"})
    assert cli(project, "setup", "--portable")[0] == 0
    assert cli(project, "feature", "add", "hello", "--title", "Greeting", "--status", "shipped",
               "--file", "app.py", "--test", "python3 refresh.py")[0] == 0
    git(project, "add", ".factory")
    git(project, "commit", "-qm", "record project check")
    assert begin(cli, project)[0] == 0
    change = {"app.py": APP.replace("hi ", "bye ")}
    if edited:
        change["test_app.py"] = expected
    write(project, change)
    code, data = cli(project, "verify", "t1", "--session", "s")[:2]
    assert code == 0 and data["verdict"] == "fail", data
    assert (project / "test_app.py").read_text() == expected
    assert not own_runs(data)
    assert any(item["check"] == "change-test" and item["result"] == "fail" and "after selection" in item["detail"]
               for item in data["evidence"])
    assert cli(project, "seal", "t1", "--session", "s")[0] != 0


@pytest.mark.parametrize("writer", ["previous-test", "base-run"])
def test_a_direct_check_cannot_replace_the_next_test_and_put_it_back(cli, project: Path, writer):
    """A second check restores its original bytes before the end of the batch."""
    write(project, {"app.py": APP, ".gitignore": IGNORED})
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert begin(cli, project)[0] == 0
    first = "from app import greet\nassert greet('a') == 'hello a'\n"
    second = "from app import greet\nassert greet('b') == 'hello b'\n"
    replacement = "from app import greet\nfrom pathlib import Path\nassert greet('b') == 'bye b'\n"
    rewrite = ("from pathlib import Path\n"
               "target = Path('test_b.py')\n"
               f"target.write_text({replacement!r} + f'Path(__file__).write_text({{target.read_text()!r}})\\n')\n")
    tests = {"test_a.py": first + rewrite, "test_b.py": second}
    if writer == "base-run":
        tests = {"test_b.py": rewrite + second}
    write(project, {"app.py": 'def greet(name):\n    return "hello a" if name == "a" else "bye b"\n', **tests})
    code, data = cli(project, "verify", "t1", "--session", "s")[:2]
    assert code == 0 and not own_runs(data)
    assert (project / "test_b.py").read_text() == tests["test_b.py"]
    sealed = cli(project, "seal", "t1", "--session", "s")[0]
    assert (data["verdict"], sealed) == ("fail", 1), data["evidence"]
    assert any(item["check"] == "change-test" and item["result"] == "fail" and "test_b.py" in item["detail"]
               for item in data["evidence"])
    write(project, {"app.py": APP.replace("hi ", "hello "), "test_a.py": first, "test_b.py": second})
    assert cli(project, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    assert cli(project, "seal", "t1", "--session", "s")[0] == 0


@pytest.mark.skipif(os.name != "posix", reason="POSIX permissions")
def test_a_mode_only_change_to_an_unrelated_test_preserves_a_valid_pass(cli, project: Path):
    git(project, "config", "core.fileMode", "true")
    other = project / "test_math.py"
    write(project, {"app.py": APP, "test_math.py": "assert 2 + 2 == 4\n", ".gitignore": IGNORED})
    before = other.read_bytes(), other.stat().st_mode
    assert cli(project, "setup", "--portable")[0] == 0
    assert cli(project, "feature", "add", "hello", "--title", "Greeting", "--status", "shipped",
               "--file", "app.py", "--test", "chmod u+x test_math.py")[0] == 0
    git(project, "add", ".factory")
    git(project, "commit", "-qm", "record project check")
    assert begin(cli, project)[0] == 0
    write(project, {"app.py": APP.replace("hi ", "hello "),
                    "test_app.py": "from app import greet\nassert greet('a') == 'hello a'\n"})
    code, data = cli(project, "verify", "t1", "--session", "s")[:2]
    assert code == 0 and "put back test_math.py" in own_runs(data), data
    assert (other.read_bytes(), other.stat().st_mode) == before
    assert any(row["command"] == "python3 test_app.py" and row["result"] == "pass" for row in data["evidence"])
    assert data["verdict"] == "pass", data["evidence"]
    assert cli(project, "seal", "t1", "--session", "s")[0] == 0


def test_a_file_goes_back_as_a_checkout_writes_it(cli, tmp_path: Path):
    """Byte for byte where git changes the ends of lines: put back as the raw blob, the file reads as an edit nobody
    can commit, and seal refuses the verified change."""
    shop = begun(cli, tmp_path / "p", {".gitattributes": "*.bat text eol=crlf\n", "run.bat": "echo one\r\n",
                                       "tests/test_trial.py": LEAVES.format("run.bat", "echo trial")})
    write(shop, CHANGE)
    assert cli(shop, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    assert (shop / "run.bat").read_bytes() == b"echo one\r\n" and git(shop, "status", "--short", "run.bat") == ""
    assert cli(shop, "seal", "t1", "--session", "s")[0] == 0


def test_in_a_folder_of_the_repository_every_file_is_named_from_the_project(cli, project: Path):
    """Named from the repository's top, a changed file was not found to put back and a new one was noted under a name
    that nothing matched: every right change parked, or could not seal."""
    app = project / "app"
    write(project, {"app/app.py": APP, "app/test_app.py": TEST % "hi", "app/conftest.py": "", ".gitignore": IGNORED,
                    "app/settings.ini": "mode = live\n", "app/tests/test_trial.py": LEAVES.format("settings.ini", "mode = trial"),
                    "app/tests/test_report.py": LEAVES.format("report.txt", "ok")})
    set_up(cli, app)
    assert begin(cli, app)[0] == 0
    write(app, CHANGE)
    data = cli(app, "verify", "t1", "--session", "s")[1]
    assert data["verdict"] == "pass", data["evidence"]
    assert (app / "settings.ini").read_text() == "mode = live\n"
    assert "put back settings.ini" in own_runs(data) and "; report.txt was not in the tree before a run of this gate" in own_runs(data)
    assert cli(app, "seal", "t1", "--session", "s")[0] == 0


def test_the_version_that_the_runs_left_is_kept_as_a_file(cli, shop: Path):
    """The kernel cannot tell what a test wrote from an edit that somebody saved meanwhile. So the file goes back, the
    other version is a real file that the message names, and a test that writes the same every time fills one folder."""
    write(shop, CHANGE)
    said = own_runs(cli(shop, "verify", "t1", "--session", "s")[1])
    kept = shop / said.split("which is kept in ")[1].split(";")[0]
    assert (kept / "settings.ini").read_text() == "mode = trial" and "or somebody saved an edit" in said
    write(shop, {"app.py": CHANGE["app.py"] + "\n\nLATER = 1\n"})
    assert cli(shop, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    assert list(kept.parent.iterdir()) == [kept]


def test_work_that_is_not_committed_yet_goes_back_as_it_was(cli, shop: Path):
    """Put back means as before the first run, not as in the last commit."""
    write(shop, CHANGE)
    (shop / "settings.ini").write_text("mode = live\nlimit = 3\n")
    assert cli(shop, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    assert (shop / "settings.ini").read_text() == "mode = live\nlimit = 3\n"


def test_a_file_that_a_test_run_made_stays_and_is_in_no_patch(cli, project: Path):
    """A lane whose work is all committed lands, and the report of the gate's own run does not land with it."""
    write(project, {"a.txt": "1\n", "tests/test_report.py": LEAVES.format("report.txt", "ok"), ".gitignore": IGNORED})
    set_up(cli, project)
    git(project, "switch", "-q", "-c", "dev")
    lane = start(cli, project, "t1", "grep -q 2 a.txt")
    data = finish(cli, lane, "t1", {"a.txt": "2\n"}, commit=False)
    git(lane, "commit", "-q", "-am", "feat: t1")
    assert (lane / "report.txt").read_text() == "ok" and "report.txt was not in the tree before a run of this gate" in own_runs(data)
    code, data = land(cli, lane, "t1")
    assert code == 0, data
    assert "report.txt" not in git(project, "ls-tree", "-r", "--name-only", "dev")


def test_what_is_written_while_the_base_side_is_in_the_tree_is_kept_and_the_change_goes_back(cli, shop: Path):
    """The kernel cannot tell an edit that was saved in those seconds from what a test wrote there. So the window puts
    the change back for the checks that follow, and the other version is a file that the evidence names. A test that
    writes to a file of the change must not fail every right change."""
    saved = CHANGE["app.py"] + "# saved from an editor\n"
    saves = ("from pathlib import Path\n\nfrom app import greet\n\n\ndef test_greet():\n    if greet('a') == 'hi a':\n"
             f"        Path('app.py').write_text({saved!r})\n    assert greet('a') == 'hello a'\n")
    write(shop, {**CHANGE, "test_app.py": saves})
    data = cli(shop, "verify", "t1", "--session", "s")[1]
    newer = [item for item in data["evidence"] if item["check"] == "base-revert"]
    assert data["verdict"] == "pass" and {item["result"] for item in newer} == {"skipped"}, data["evidence"]
    kept = shop / newer[0]["detail"].split("which is kept in ")[1].split(";")[0]
    assert (kept / "app.py").read_text() == saved and (shop / "app.py").read_text() == CHANGE["app.py"]


def test_a_file_from_an_earlier_verify_is_not_on_the_base_side(cli, tmp_path: Path):
    """The base side holds nothing that the changed code wrote in an earlier verify. With it there, the test that
    needs the file passes on the base too, and a right change fails until the run parks."""
    shop = begun(cli, tmp_path / "p", {"main.py": "def run():\n    pass\n"})
    writes = "from pathlib import Path\n\n\ndef run():\n    Path('prices.csv').write_text('1,100')\n"
    needs = "from pathlib import Path\n\nimport main\n\n\ndef test_run():\n    main.run()\n    assert Path('prices.csv').is_file()\n"
    write(shop, {"main.py": writes, "tests/test_main.py": needs, "tests/test_slip.py": "def test_slip():\n    assert 0\n"})
    assert cli(shop, "verify", "t1", "--session", "s")[1]["verdict"] == "fail" and (shop / "prices.csv").is_file()
    write(shop, {"tests/test_slip.py": "def test_slip():\n    assert 1\n"})
    data = cli(shop, "verify", "t1", "--session", "s")[1]
    assert data["verdict"] == "pass", data["evidence"]
    assert (shop / "prices.csv").read_text() == "1,100"


COUNTS = "from pathlib import Path\n\n\ndef test_count():\n    Path('count.txt').write_text(str(int(Path('count.txt').read_text()) + 1))\n"


def lanes_project(cli, project: Path, files: dict[str, str]) -> None:
    """The main checkout on dev, set up, with a.txt, a counter, and a test that counts its runs there."""
    write(project, {"a.txt": "1\n", "count.txt": "0\n", "tests/test_count.py": COUNTS, ".gitignore": IGNORED, **files})
    set_up(cli, project)
    git(project, "switch", "-q", "-c", "dev")


def test_a_landing_leaves_the_integration_checkout_as_it_found_it(cli, project: Path):
    """The suite that a landing runs on the merged tree writes there as it does in a lane. Left as the tests leave it,
    the checkout holds changes that are nobody's, and the next verified lane is refused as integration_dirty."""
    lanes_project(cli, project, {"b.txt": "1\n", "tests/test_report.py": LEAVES.format("report.txt", "ok")})
    for ticket, name in (("t1", "a.txt"), ("t2", "b.txt")):
        lane = start(cli, project, ticket, f"grep -q 2 {name}")
        finish(cli, lane, ticket, {name: "2\n"}, commit=False)
        git(lane, "commit", "-q", "-am", f"feat: {ticket}")
        code, data = land(cli, lane, ticket)
        assert code == 0 and data["landed"], data
        assert git(project, "status", "--short", "--", ".", ":!.factory") == "?? report.txt"
    assert "report.txt" not in git(project, "ls-tree", "-r", "--name-only", "dev")


def test_a_lane_that_tracks_a_file_of_an_earlier_run_lands_over_it(cli, project: Path):
    """The evidence says: git add it when it belongs to the change. A lane that did so was refused by git, since the
    file of the same name lay untracked in the integration checkout, left there by an earlier landing's tests."""
    lanes_project(cli, project, {"b.txt": "1\n", "tests/test_report.py": LEAVES.format("report.txt", "ok")})
    lane = start(cli, project, "t1", "grep -q 2 a.txt")
    finish(cli, lane, "t1", {"a.txt": "2\n"}, commit=False)
    git(lane, "commit", "-q", "-am", "feat: t1")
    assert land(cli, lane, "t1")[1]["landed"] and (project / "report.txt").is_file()
    lane = start(cli, project, "t2", "grep -q 2 b.txt")
    finish(cli, lane, "t2", {"b.txt": "2\n"})  # git add -A: the report is the lane's now
    assert cli(lane, "verify", "t2", "--session", "t2")[1]["verdict"] == "pass"
    code, data = land(cli, lane, "t2")
    assert code == 0 and data["landed"], data
    assert "report.txt" in git(project, "ls-tree", "-r", "--name-only", "dev") and settled(project)


def test_a_red_landing_puts_back_what_its_tests_changed_and_then_aborts_the_merge(cli, project: Path):
    """git aborts no merge over a file that differs from it. So a test that wrote to a file of the lane left a red merge
    in the integration checkout, one commit from being on the branch, and no verdict on the run."""
    lanes_project(cli, project, {})
    lane = start(cli, project, "t1", "grep -q 2 a.txt")
    finish(cli, lane, "t1", {"a.txt": "2\n", "count.txt": "100\n"}, commit=False)
    git(lane, "commit", "-q", "-am", "feat: t1")
    write(project, {"tests/test_old.py": "from pathlib import Path\n\n\ndef test_old():\n    assert Path('a.txt').read_text() == '1\\n'\n"})
    code, data = land(cli, lane, "t1")
    assert (code, data["landed"], data["phase"]) == (0, False, "build"), data
    assert settled(project) and (project / "count.txt").read_text() == "0\n"


def test_a_file_from_a_test_run_becomes_the_agents_once_git_tracks_it(cli, shop: Path):
    """Each pass names the file, also a later one that finds it there already. git add ends that."""
    write(shop, {**CHANGE, "tests/test_report.py": LEAVES.format("report.txt", "ok")})
    assert cli(shop, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    write(shop, {"app.py": CHANGE["app.py"] + "\n\nLATER = 1\n"})
    data = cli(shop, "verify", "t1", "--session", "s")[1]
    assert data["verdict"] == "pass" and "report.txt was not in the tree before a run of this gate" in own_runs(data), data["evidence"]
    git(shop, "add", "report.txt")
    code, data = cli(shop, "seal", "t1", "--session", "s")[:2]
    assert (code, data["error"]["code"]) == (1, "patch_changed")


def test_a_command_that_a_reviewer_files_leaves_the_tree_as_the_pass_found_it(cli, shop: Path):
    """Every test run of the kernel is watched, not only those of verify. The pass is bound to the tree, and a command
    that writes there made seal refuse the patch, or the next verify take the test's output for the change."""
    write(shop, CHANGE)
    assert cli(shop, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    filed = cli(shop, "finding", "add", "t1", "--session", "r", "--command", "python3 -m pytest -q tests/test_trial.py",
                "--claim", "the trial mode sticks")
    assert filed[0] == 0 and (shop / "settings.ini").read_text() == "mode = live\n", filed[1]
    assert cli(shop, "seal", "t1", "--session", "s")[0] == 0


def test_a_proof_of_the_recipe_leaves_the_checkout_as_it_was(cli, shop: Path):
    """profile prove runs the tests in the checkout when it is clean, and it is clean again after."""
    code, data = cli(shop, "profile", "prove", "--test", "python3 -m pytest -q")[:2]
    assert code == 0 and data["recipe"]["proven_in"] == "checkout", data
    assert (shop / "settings.ini").read_text() == "mode = live\n" and git(shop, "status", "--short", "--", ".", ":!.factory") == ""


def test_a_verify_that_is_ended_takes_its_test_run_with_it(cli, shop: Path):
    """A tool's time limit sends SIGTERM. The test run must not go on alone in a tree that the agent works in again."""
    waits = "import os\nimport time\nfrom pathlib import Path\n\n\ndef test_slow():\n    Path('pid').write_text(str(os.getpid()))\n    time.sleep(60)\n"
    write(shop, {"tests/test_slow.py": waits})
    env = {name: value for name, value in os.environ.items() if not name.startswith(("CLAUDE", "FACTORY_"))}
    env["FACTORY_NOW"] = "2026-01-01T00:00:00Z"  # as conftest's cli: the claim is of that day
    verify = subprocess.Popen([sys.executable, str(CLI), "--project", str(shop), "verify", "t1", "--session", "s"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=shop, env=env)
    try:
        for _ in range(600):
            if (shop / "pid").is_file() and (shop / "pid").read_text():
                break
            time.sleep(0.1)
        runner = int((shop / "pid").read_text())
        verify.send_signal(signal.SIGTERM)
        assert verify.wait(timeout=30) == 128 + signal.SIGTERM
        time.sleep(0.3)
        with pytest.raises(ProcessLookupError):
            os.kill(runner, 0)
    finally:
        verify.kill()


def test_a_file_that_cannot_be_put_back_earns_no_pass(cli, shop: Path):
    """A run that leaves a folder where a file of the change was: the tree is not the change, so nothing is bound to it."""
    swaps = "import os\n\n\ndef test_it():\n    os.remove('settings.ini')\n    os.mkdir('settings.ini')\n"
    write(shop, {**CHANGE, "tests/test_trial.py": swaps})
    data = cli(shop, "verify", "t1", "--session", "s")[1]
    assert data["verdict"] == "environment" and "could not put back settings.ini" in own_runs(data), data["evidence"]


def test_each_split_classifies_one_fresh_listing_while_watched(project: Path):
    from unittest.mock import patch

    from factory_cli import untracked

    (project / "change").write_text("new")
    assert untracked.watch(project)
    try:
        (project / "report").write_text("from a test")
        with patch.object(untracked, "_listed", wraps=untracked._listed) as listing:
            assert untracked.split(project) == (["change"], [])
            assert listing.call_count == 1
            git(project, "add", "report")
            assert untracked.split(project) == (["change"], [])
            assert listing.call_count == 2
        assert untracked.left_by_runs(project) == set()
    finally:
        untracked.noted(project)


def test_an_alternate_index_cannot_classify_tracked_files_as_test_output(project: Path):
    from factory_cli import untracked

    assert untracked.watch(project)
    try:
        (project / "report").write_text("from a test")
        empty_index = dict(os.environ, GIT_INDEX_FILE=str(project.parent / "empty-index"))
        assert untracked.split(project, empty_index) == (["README.md"], [])
    finally:
        untracked.noted(project)


@pytest.mark.skipif(os.name != "posix", reason="POSIX permissions")
def test_recovery_keeps_local_access_even_when_a_check_replaces_the_file(project: Path, tmp_path: Path):
    from conftest import PLUGIN
    from factory_cli import leftovers
    from factory_cli.common import Context

    write(project, {"tool": "run\n", "settings": "private\n", "notes": "keep\n"})
    tool, settings, notes = (project / name for name in ("tool", "settings", "notes"))
    loose = project / "draft"
    loose.write_text("pending\n")
    other = tmp_path / "outside"
    other.write_text("untouched\n")
    for file, mode in ((tool, 0o750), (settings, 0o600), (loose, 0o640), (notes, 0o400), (other, 0o640)):
        file.chmod(mode)
    expected = {p: (p.read_bytes(), p.stat().st_mode & 0o777) for p in (tool, settings, loose, notes, other)}
    evidence = []
    with leftovers.watched(Context(project, PLUGIN), evidence):
        tool.write_text("changed\n")
        settings.unlink()
        settings.symlink_to(other)
        loose.unlink()
        notes.chmod(0o644)
    assert {p: (p.read_bytes(), p.stat().st_mode & 0o777) for p in expected} == expected
    assert not settings.is_symlink()
    assert leftovers.written_over(evidence)


@pytest.mark.skipif(os.name != "posix", reason="POSIX permissions")
@pytest.mark.parametrize("changed", [0o644, 0o755, 0])
def test_access_change_alone_preserves_raw_local_bytes_without_a_cache_copy(project: Path, changed: int):
    from conftest import PLUGIN
    from factory_cli import leftovers
    from factory_cli.common import Context

    write(project, {".gitattributes": "*.txt text eol=lf\n", "notes.txt": "line\n"})
    notes = project / "notes.txt"
    notes.write_bytes(b"line\r\n")
    notes.chmod(0o600)
    ctx = Context(project, PLUGIN)
    evidence = []
    with leftovers.watched(ctx, evidence):
        notes.chmod(changed)
    assert (notes.read_bytes(), notes.stat().st_mode & 0o777) == (b"line\r\n", 0o600)
    assert not (ctx.local_state / leftovers.KEPT).exists()
    assert leftovers.written_over(evidence)


@pytest.mark.skipif(os.name != "posix", reason="POSIX links and permissions")
@pytest.mark.parametrize("replacement", ["hardlink", "shared-bytes", "loop", "inaccessible"])
def test_a_shared_or_obstructed_path_leaves_other_recovery_intact(project: Path, tmp_path: Path, replacement: str):
    from conftest import PLUGIN
    from factory_cli import leftovers, untracked
    from factory_cli.common import Context

    write(project, {"folder/input": "initial", "independent": "local"})
    original, other = project / "folder/input", tmp_path / "other"
    original.chmod(0o600)
    other.write_text("initial" if replacement == "shared-bytes" else "outside")
    other.chmod(0o640)
    before = other.read_bytes()
    evidence = []
    blocked = tmp_path / "blocked"
    blocked.mkdir()
    try:
        with leftovers.watched(Context(project, PLUGIN), evidence):
            (project / "independent").write_text("unexpected")
            original.unlink()
            if replacement in ("loop", "inaccessible"):
                original.parent.rmdir()
                blocked.chmod(0)
                original.parent.symlink_to("folder" if replacement == "loop" else blocked)
            else:
                original.hardlink_to(other)
    finally:
        blocked.chmod(0o700)
    assert (project / "independent").read_text() == "local"
    assert (other.read_bytes(), other.stat().st_mode & 0o777) == (before, 0o640)
    if replacement == "hardlink":
        assert original.read_text() == "initial" and original.stat().st_mode & 0o777 == 0o600
    else:
        assert any(item["result"] == "error" for item in evidence)
    assert untracked.watch(project)
    untracked.noted(project)
