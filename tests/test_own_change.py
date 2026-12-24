"""What counts as a run's own change (unmerged.own_start): what its branch adds, never what others landed and it took in."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import PLUGIN, git
from factory_cli import unmerged
from factory_cli.common import Context
from test_first_run import APP, TEST, begin, repository, set_up
from test_overturned import write

HELLO = {"app.py": APP.replace("hi ", "hello "), "test_app.py": TEST % "hello"}
UNTESTED = {"app.py": APP + "\n\ndef part(name):\n    return 'bye ' + name\n"}
RENAMED = {"app.py": APP.replace("name", "who")}
MUL = {"mul.py": "def mul(a, b):\n    return a * b\n",
       "test_mul.py": "from mul import mul\n\n\ndef test_mul():\n    assert mul(2, 3) == 6\n"}
MIGRATION = {"db/migrations/0001.sql": "select 1;\n"}
MERGED, REBASED = ("merge", "-q", "--no-edit", "main"), ("rebase", "-q", "main")
TAKEN_IN = pytest.mark.parametrize("how", [MERGED, REBASED], ids=["merged in", "rebased"])


@pytest.fixture
def desk(cli, tmp_path: Path) -> Path:
    """A project set up as factory:setup does it, with t1 open on factory/t1."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    return project


def landed(project: Path, files: dict[str, str]) -> None:
    """Another ticket's work reaches main."""
    own = git(project, "branch", "--show-current")
    git(project, "switch", "-q", "main")
    write(project, files, "feat: theirs")
    git(project, "switch", "-q", own)


def verify(cli, project: Path, *more: str) -> tuple[dict, dict[str, str]]:
    code, data = cli(project, "verify", "t1", "--session", "s", *more)[:2]
    assert code == 0, data
    return data, {item["check"]: item["result"] for item in data["evidence"]}


def test_a_test_that_lay_there_untracked_before_the_run_is_no_proof_of_its_change(cli, tmp_path: Path):
    """A person's new module and its test were in no commit when the run began. The base side has no such module, so the old
    test is red there whatever the run did, and a wrong function passed on it."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    for name, text in MUL.items():
        (project / name).write_text(text, encoding="utf-8")
    assert begin(cli, project)[0] == 0
    write(project, {"mul.py": MUL["mul.py"] + "\n\ndef sub(a, b):\n    return a * b\n"})
    for commit in (False, True):  # seal asks for the file to be committed: it stays the person's own
        if commit:
            write(project, {"test_mul.py": MUL["test_mul.py"]})
        data, results = verify(cli, project)
        assert (data["verdict"], results["discriminate"]) == ("fail", "fail") and "change-test" not in results, data["evidence"]
        assert "test_mul.py lay there untracked before the run began" in next(e["detail"] for e in data["evidence"] if e["check"] == "discriminate")
    write(project, {"test_mul.py": MUL["test_mul.py"] + "\n\ndef test_sub():\n    from mul import sub\n    assert sub(3, 2) == 6\n"})
    data, results = verify(cli, project)
    assert (data["verdict"], results["change-test"]) == ("pass", "pass"), data["evidence"]


@TAKEN_IN
def test_a_test_that_another_ticket_landed_earns_no_pass(cli, desk: Path, how: tuple):
    """It is red on the old base and green now, and says nothing about this change."""
    write(desk, UNTESTED)
    landed(desk, MUL)
    git(desk, *how)
    data, results = verify(cli, desk)
    assert (data["verdict"], results["discriminate"]) == ("fail", "fail") and "change-test" not in results


def test_a_claim_that_nobody_notices_stays_a_numbered_line_once_the_base_moved(cli, desk: Path):
    write(desk, RENAMED)
    landed(desk, MUL)
    git(desk, *REBASED)
    data, results = verify(cli, desk, "--same-behaviour")
    assert (data["verdict"], results["same-behaviour"]) == ("pass", "skipped")


def test_a_protected_file_that_others_landed_does_not_park_the_run(cli, desk: Path):
    write(desk, HELLO)
    landed(desk, MIGRATION)
    git(desk, *REBASED)
    data, _ = verify(cli, desk)
    assert (data["verdict"], data["tier"]) == ("pass", "low")


def test_a_failure_that_others_landed_does_not_reopen_the_run(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    write(project, {"check.py": "def test_it():\n    pass\n"})  # not collected, so verify does not see it broken
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    write(project, HELLO)
    landed(project, {"check.py": "def test_it():\n    assert False\n"})
    git(project, *MERGED)
    assert verify(cli, project)[0]["verdict"] == "pass"
    cli(project, "finding", "add", "t1", "--session", "reviewer", "--command", "python3 -m pytest -q check.py", "--claim", "it is broken")
    data = cli(project, "review", "t1", "--session", "s")[1]
    assert ([finding["status"] for finding in data["findings"]], data["phase"]) == (["pre-existing"], "integrate")


def test_an_example_can_be_corrected_until_the_run_itself_changes_the_code(cli, desk: Path):
    """What the branch took in is no code that the example could be bent to fit."""
    here = ".factory/tickets/t1/examples"
    write(desk, {f"{here}/accept-a.sh": "# run: test -f shiped.txt\n", f"{here}/NO_REJECT.md": "Nothing is refused.\n"})
    assert cli(desk, "freeze", "t1")[0] == 0
    landed(desk, MUL)
    git(desk, *MERGED)
    assert cli(desk, "freeze", "t1", "--undo")[:2] == (0, {"ticket": "t1", "frozen": False})


def test_a_run_on_a_branch_with_older_commits_answers_for_none_of_the_others(cli, tmp_path: Path):
    """The user's own branch: neither its older commits nor what main brought in are this run's."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    git(project, "switch", "-q", "-c", "feature-x")
    write(project, MUL)
    assert begin(cli, project)[1]["branch"] == "feature-x"
    landed(project, MIGRATION)
    write(project, UNTESTED)
    git(project, *MERGED)
    data, results = verify(cli, project)
    assert (data["verdict"], data["tier"]) == ("fail", "low") and "change-test" not in results


def own(project: Path, base: str) -> list[str]:
    """The files that differ from where the change of t2, cut from base, starts."""
    record = {"ticket": "t2", "branch": "t2", "base_sha": base}
    start = unmerged.own_start(Context(project=project, plugin_root=PLUGIN), record)
    return git(project, "diff", "--name-only", start).split()


def stacked(project: Path) -> str:
    """t2 cut from t1, which is not merged, each with a file of its own; main has moved on. Returns where t2 was cut."""
    git(project, "switch", "-q", "-c", "t1")
    write(project, {"one.txt": "1\n"})
    base = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", "-c", "t2")
    write(project, {"two.txt": "2\n"})
    landed(project, {"theirs.txt": "x\n"})
    return base


@TAKEN_IN
def test_a_run_cut_from_unmerged_work_answers_for_neither_that_nor_what_landed(project: Path, how: tuple):
    base = stacked(project)
    assert own(project, base) == ["two.txt"]
    git(project, *how)
    assert own(project, base) == ["two.txt"]


def test_what_the_ticket_below_added_since_is_not_this_runs(project: Path):
    """t1 went on after t2 was cut from it, and t2 took that in."""
    base = stacked(project)
    runs = project / ".factory" / "runs"
    runs.mkdir(parents=True)
    (runs / "t1.json").write_text('{"ticket": "t1", "branch": "t1", "phase": "integrate", "history": []}\n', encoding="utf-8")
    git(project, "switch", "-q", "t1")
    write(project, {"more.txt": "1\n"})
    git(project, "switch", "-q", "t2")
    git(project, "merge", "-q", "--no-edit", "t1")
    assert own(project, base) == ["two.txt"]


REVIEWED = {"one.txt": "1, as reviewed\n", "theirs.txt": "x\n", ".github/workflows/ci.yml": "on: push\n"}


def onto(project: Path) -> None:
    git(project, "rebase", "-q", "--onto", "main", "t1", "t2")


def resolved(project: Path) -> None:
    """main is merged in, and where the two differ main's lines are kept."""
    git(project, "merge", "-q", "--no-edit", "-X", "theirs", "main")


@pytest.mark.parametrize("how", [onto, resolved], ids=["rebased onto main", "main merged in"])
def test_what_landed_is_not_this_runs_though_the_ticket_below_was_merged_with_a_difference(project: Path, how):
    """What the run was cut from and what it took in conflict: no commit holds both as they are. What was taken in
    stands, so a test that others landed earns no pass, and a file that only they changed parks nothing."""
    git(project, "switch", "-q", "-c", "t1")
    write(project, {"one.txt": "1\n"})
    base = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", "-c", "t2")
    write(project, {"two.txt": "2\n"})
    landed(project, REVIEWED)
    how(project)
    assert own(project, base) == ["two.txt"]


@pytest.mark.parametrize("remotes", [("origin", "upstream"), ("upstream",), ("one", "two")], ids=" and ".join)
def test_what_a_branch_takes_in_from_a_remote_is_not_its_own_whatever_the_remote_is_called(project: Path, tmp_path: Path, remotes: tuple):
    """A fork takes the upstream's main in, which origin does not have."""
    for name in remotes:
        git(tmp_path, "init", "-q", "--bare", f"{name}.git")
        git(project, "remote", "add", name, str(tmp_path / f"{name}.git"))
        git(project, "push", "-q", name, "main")
    base = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", "-c", "theirs")
    write(project, {"theirs.txt": "x\n"})
    git(project, "push", "-q", remotes[-1], "theirs:main")
    git(project, "switch", "-q", "-c", "t2", "main")
    write(project, {"two.txt": "2\n"})
    git(project, "rebase", "-q", f"{remotes[-1]}/main")
    assert own(project, base) == ["two.txt"]


def test_verify_says_so_when_a_shared_branch_already_holds_every_commit_of_the_run(cli, desk: Path):
    """git does not record which of the two took the other's commits, so nothing is left to tell apart. No attempt is spent."""
    write(desk, HELLO)
    git(desk, "branch", "-f", "main", "HEAD")
    code, data = cli(desk, "verify", "t1", "--session", "s")[:2]
    assert (code, data["error"]["code"]) == (1, "already_merged"), data
    assert "main holds every commit of factory/t1" in data["error"]["message"]
    assert json.loads((desk / ".factory" / "runs" / "t1.json").read_text(encoding="utf-8"))["attempts"] == 0


def test_a_branch_brought_up_to_the_shared_one_is_judged_on_what_the_tree_adds(cli, desk: Path):
    """The branch has no commit that main lacks, and its work is in the tree."""
    landed(desk, MUL)
    git(desk, *MERGED)
    for name, text in HELLO.items():
        (desk / name).write_text(text, encoding="utf-8")
    data, results = verify(cli, desk)
    assert (data["verdict"], results["change-test"]) == ("pass", "pass") and "test_mul" not in json.dumps(data["evidence"])
