"""Where the verified work of a ticket is (unmerged.work) and whether the shared branch holds it (unmerged.merged).

The work is the commit that passed, not what its branch points to now: a follow-up may have moved the branch on. The
shared branch holds it when merging it in changes nothing, whatever the commits are called there.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import PLUGIN, git
from factory_cli import begin, project as marks, runs, unmerged
from factory_cli.common import Context
from test_branch_state import HOST, comes_after, done, fast_lane
from test_land import finish, integration, start
from test_overturned import write

LINES = "one\ntwo\nthree\nfour\nfive\nsix\n"


def ctx(project: Path) -> Context:
    return Context(project=project, plugin_root=PLUGIN)


def squashed(project: Path, branch: str, also: dict[str, str] | None = None) -> None:
    """main takes the branch as one commit of its own, with a difference when also names one."""
    git(project, "switch", "-q", "main")
    git(project, "merge", "-q", "--squash", branch)
    for name, text in (also or {}).items():
        (project / name).write_text(text, encoding="utf-8")
    git(project, "commit", "-qam", f"{branch} (#1)")


@pytest.fixture
def forked(project: Path) -> Path:
    """main with a file of six lines, and a branch t1 that changes the last of them and, in a second commit, adds a file."""
    write(project, {"f.txt": LINES})
    git(project, "switch", "-q", "-c", "t1")
    write(project, {"f.txt": LINES.replace("six", "SIX")})
    write(project, {"new.txt": "1\n"})
    return project


def test_a_squash_counts_though_the_shared_branch_changed_the_line_beside_it(forked: Path):
    """git merges the two cleanly; only the lines around the change differ, which a comparison of patches counts."""
    git(forked, "switch", "-q", "main")
    write(forked, {"f.txt": LINES.replace("four", "FOUR")})
    squashed(forked, "t1")
    write(forked, {"other.txt": "x\n"})
    assert unmerged.merged(ctx(forked), "main", "t1")


def test_a_squash_of_the_upper_ticket_counts_once_the_lower_one_is_squashed_too(forked: Path):
    """The upper branch holds the commits of both, and main holds each as one commit of its own."""
    git(forked, "switch", "-q", "-c", "t2")
    write(forked, {"two.txt": "2\n"})
    write(forked, {"test_two.txt": "2\n"})
    squashed(forked, "t1")
    assert not unmerged.merged(ctx(forked), "main", "t2")
    squashed(forked, "t2")
    assert unmerged.merged(ctx(forked), "main", "t2")


def test_a_squash_counts_after_the_shared_branch_went_on_in_the_same_lines(forked: Path):
    squashed(forked, "t1")
    write(forked, {"f.txt": LINES.replace("six", "6")})
    assert unmerged.merged(ctx(forked), "main", "t1")


def test_a_merge_that_changed_the_work_holds_something_else(forked: Path):
    squashed(forked, "t1", {"f.txt": LINES.replace("six", "SIX, as reviewed")})
    assert not unmerged.merged(ctx(forked), "main", "t1")


def test_the_work_of_a_run_is_the_commit_that_passed_wherever_its_branch_went(cli, project: Path):
    """Somebody commits on the branch after the seal, as a follow-up does."""
    integration(cli, project)
    done(cli, project, "t1")
    passed = git(project, "rev-parse", "HEAD")
    write(project, {"a.txt": "verified by nobody\n"})
    found = unmerged.work(ctx(project), runs.load(ctx(project), "t1"))
    assert found == {"ticket": "t1", "commit": passed, "branch": "factory/t1", "worktree": str(project.resolve()), "merged": False}
    git(project, "branch", "-f", "dev", passed)
    assert unmerged.work(ctx(project), runs.load(ctx(project), "t1"))["merged"]


def test_the_work_of_a_lane_names_the_checkout_that_has_its_branch(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "test -f built.txt")
    finish(cli, lane, "t1", {"built.txt": "x\n"})
    found = unmerged.work(ctx(project), runs.load(ctx(project), "t1"))
    assert (found["worktree"], found["commit"]) == (str(lane.resolve()), git(lane, "rev-parse", "HEAD"))


def test_a_ticket_that_comes_after_starts_from_the_commit_that_passed(cli, project: Path):
    """Not from the commits a follow-up has made on that branch since, which nobody verified."""
    integration(cli, project)
    done(cli, project, "t1")
    passed = git(project, "rev-parse", "HEAD")
    write(project, {"a.txt": "verified by nobody\n"})
    comes_after(project, "t2", "t1")
    code, begun, _ = cli(project, "begin", "t2", "--session", "h1", env=HOST)
    assert (code, begun["base_sha"]) == (0, passed), begun
    assert (project / "a.txt").read_text(encoding="utf-8") == "1\n"


def test_the_report_of_a_follow_up_does_not_name_the_merged_ticket_whose_branch_it_is_on(cli, project: Path):
    """The director merges t1 as it was sealed while the follow-up goes on, on the same branch."""
    integration(cli, project)
    done(cli, project, "t1")
    git(project, "branch", "-f", "dev", "HEAD")
    code, begun, _ = cli(project, "begin", "t1-more", "--session", "h1", "--ask", "Do more.", "--branch", "factory/t1", env=HOST)
    assert (code, begun["branch"]) == (0, "factory/t1"), begun
    write(project, {"more.txt": "more\n", "test_more.py": "import pathlib\nassert pathlib.Path('more.txt').is_file()\n"})
    assert cli(project, "verify", "t1-more", "--session", "h1", "--timeout", "30", env=HOST)[1]["verdict"] == "pass"
    report = cli(project, "seal", "t1-more", "--session", "h1", env=HOST)[1]["report"]
    assert report["builds_on"] == [] and "not merged either" not in report["summary"]


@pytest.mark.parametrize("merged_first", [False, True], ids=["cut before the merge", "cut after the merge"])
def test_a_ticket_starts_only_where_the_merged_work_it_comes_after_is_too(cli, project: Path, merged_first: bool):
    """t1 is merged and t3 is not: the branch of t3 is a start only when it holds the work of t1 as well."""
    integration(cli, project)
    done(cli, project, "t1")
    if merged_first:
        git(project, "branch", "-f", "dev", "HEAD")
    git(project, "switch", "-q", "dev")
    done(cli, project, "t3")
    third = git(project, "rev-parse", "HEAD")
    git(project, "branch", "-f", "dev", "factory/t1")
    comes_after(project, "t4", "t1, t3")
    code, data, _ = cli(project, "begin", "t4", "--session", "h1", env=HOST)
    if merged_first:
        assert (code, data["base_sha"]) == (0, third) and (project / "t1.txt").is_file(), data
    else:
        assert (code, data["error"]["code"]) == (1, "after_apart"), data
        assert "t1 is in dev, t3 on factory/t3" in data["error"]["message"]


def test_a_detached_head_at_a_runs_commit_is_that_runs_branch(cli, project: Path, tmp_path: Path):
    """Unattended with a remote, the next ticket does not build on a run it does not name, however HEAD got there."""
    integration(cli, project)
    dev = git(project, "rev-parse", "dev")
    git(tmp_path, "init", "-q", "--bare", "origin.git")
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    done(cli, project, "t1")
    git(project, "switch", "-q", "--detach")
    was, marks.unattended = marks.unattended, lambda _ctx: True
    try:
        assert begin._default_base(ctx(project), "t2", None) == dev
    finally:
        marks.unattended = was


def changed(cli, project: Path, ticket: str, files: dict[str, str], seal: bool = True) -> dict:
    """A fast run on top of whatever is checked out, which changes files and passes; sealed unless told otherwise."""
    begun = fast_lane(cli, project, ticket)
    write(project, files)
    assert cli(project, "verify", ticket, "--session", "h1", "--timeout", "30", env=HOST)[1]["verdict"] == "pass"
    return cli(project, "seal", ticket, "--session", "h1", env=HOST)[1] if seal else begun


def test_the_shared_branch_holds_a_run_once_it_holds_a_later_run_that_went_on_in_its_files(cli, project: Path):
    """One squash of the upper branch carries both, with later edits of the lower one's files: merging the lower commit
    alone no longer changes nothing, and its work is held all the same. Until then it is not."""
    integration(cli, project)
    done(cli, project, "t1")
    changed(cli, project, "t2", {"t1.txt": "t1\nand more\n", "test_t1.py": "import pathlib\nassert 'more' in pathlib.Path('t1.txt').read_text()\n"})
    lower = runs.load(ctx(project), "t1")
    assert not unmerged.work(ctx(project), lower)["merged"]
    git(project, "switch", "-q", "dev")
    git(project, "merge", "-q", "--squash", "factory/t2")
    git(project, "commit", "-qm", "t1 and t2 as one")
    git(project, "branch", "-q", "-D", "factory/t1", "factory/t2")
    assert not unmerged.merged(ctx(project), "dev", unmerged.work(ctx(project), lower)["commit"])
    assert unmerged.work(ctx(project), lower)["merged"]
    begun = fast_lane(cli, project, "t3")
    assert (begun["base_sha"], begun.get("builds_on")) == (git(project, "rev-parse", "dev"), None)


def test_a_later_run_that_is_not_merged_makes_nothing_held(cli, project: Path):
    """The wrong reading to keep out: the upper run exists, and the shared branch holds neither."""
    integration(cli, project)
    done(cli, project, "t1")
    changed(cli, project, "t2", {"t2.txt": "t2\n", "test_t2.py": "import pathlib\nassert pathlib.Path('t2.txt').is_file()\n"})
    write(project, {"README.md": "something else\n"})
    assert not unmerged.work(ctx(project), runs.load(ctx(project), "t1"))["merged"]
    assert fast_lane(cli, project, "t3")["builds_on"] == [{"ticket": "t1", "branch": "factory/t1"}, {"ticket": "t2", "branch": "factory/t2"}]


@pytest.mark.parametrize("how", ["not merged", "fast-forward", "merge commit", "squash"])
def test_seal_says_whether_the_shared_branch_holds_the_work(cli, project: Path, how: str):
    """Verified in the evening, merged by the director, sealed the next day: the text for the director says what is so."""
    integration(cli, project)
    changed(cli, project, "t1", {"t1.txt": "t1\n", "test_t1.py": "import pathlib\nassert pathlib.Path('t1.txt').is_file()\n"}, seal=False)
    if how == "fast-forward":
        git(project, "branch", "-f", "dev", "HEAD")
    elif how != "not merged":
        git(project, "switch", "-q", "dev")
        git(project, "merge", "-q", *(("--squash",) if how == "squash" else ("--no-ff", "-m", "merge t1")), "factory/t1")
        git(project, "commit", "-qm", "t1 as one", *(() if how == "squash" else ("--allow-empty",)))
        git(project, "switch", "-q", "factory/t1")
    report = cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["report"]
    said = "on branch factory/t1, not merged into dev." if how == "not merged" else "on branch factory/t1, and dev holds it already."
    assert report["say"].endswith(said) and said in report["summary"]


def given_up(cli, project: Path, ticket: str) -> None:
    for phase, why in (("parked", ("--question", f"Drop {ticket}?")), ("closed", ("--detail", "the director dropped it"))):
        code, data, _ = cli(project, "run", "advance", ticket, phase, "--session", "h1", *why, env=HOST)
        assert code == 0, data


def test_a_branch_that_carries_the_commits_of_a_run_that_was_given_up_says_so(cli, project: Path):
    """Whoever merges the upper branch would bring the dropped work in unannounced: seal names it, and so does begin."""
    integration(cli, project)
    changed(cli, project, "t1", {"t1.txt": "t1\n", "test_t1.py": "import pathlib\nassert pathlib.Path('t1.txt').is_file()\n"}, seal=False)
    fast_lane(cli, project, "t2")
    write(project, {"t2.txt": "t2\n", "test_t2.py": "import pathlib\nassert pathlib.Path('t2.txt').is_file()\n"})
    given_up(cli, project, "t1")
    assert cli(project, "verify", "t2", "--session", "h1", "--timeout", "30", env=HOST)[1]["verdict"] == "pass"
    report = cli(project, "seal", "t2", "--session", "h1", env=HOST)[1]["report"]
    assert report["builds_on"] == [{"ticket": "t1", "branch": "factory/t1", "given_up": True}]
    assert "that branch also holds t1 (given up), not merged either." in report["say"]
    assert fast_lane(cli, project, "t3")["builds_on"] == [{"ticket": "t1", "branch": "factory/t1", "given_up": True},
                                                         {"ticket": "t2", "branch": "factory/t2"}]


def test_a_run_given_up_before_it_committed_anything_is_named_nowhere(cli, project: Path):
    integration(cli, project)
    done(cli, project, "t1")
    fast_lane(cli, project, "t2")
    given_up(cli, project, "t2")
    assert fast_lane(cli, project, "t3")["builds_on"] == [{"ticket": "t1", "branch": "factory/t1"}]


def test_the_change_of_a_run_still_holds_what_a_given_up_run_left_on_its_branch(cli, project: Path):
    """Nobody answers for dropped work, so it is never taken for somebody else's: verify judges it with the run."""
    integration(cli, project)
    fast_lane(cli, project, "t1")
    write(project, {"t1.txt": "t1\n"})
    dropped = git(project, "rev-parse", "HEAD")
    given_up(cli, project, "t1")
    git(project, "switch", "-q", "dev")
    record = {"ticket": "t2", "branch": "factory/t2", "base_sha": git(project, "rev-parse", "dev")}
    git(project, "switch", "-q", "-c", "factory/t2")
    git(project, "merge", "-q", "--no-ff", "-m", "take t1 in", dropped)
    assert unmerged.own_start(ctx(project), record) == record["base_sha"]
