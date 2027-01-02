"""`factory land`: done means landed (ARCHITECTURE.md AD-8; approved by the director, 2026-12-13).

A run verified in a lane merges into the integration branch where that branch is checked out,
the merged tree runs the T1 set and the affected features, and only then is the run done.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import git

TIMEOUT = ("--timeout", "30")


def integration(cli, project: Path) -> None:
    """The main checkout on dev, with factory setup and a.txt committed."""
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    (project / "a.txt").write_text("1\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "factory setup")
    git(project, "switch", "-q", "-c", "dev")


def start(cli, project: Path, ticket: str, check: str) -> Path:
    """A lane cut from dev, the run begun there, and one frozen example running check."""
    lane = project.parent / f"lane-{ticket}"
    git(project, "worktree", "add", "-q", "-b", f"factory/{ticket}", str(lane), "dev")
    code, data, _ = cli(lane, "begin", ticket, "--session", ticket, "--ask", f"Do {ticket}.")
    assert code == 0, data
    folder = project / ".factory" / "tickets" / ticket / "examples"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "accept-it.sh").write_text(f"# run: sh .factory/tickets/{ticket}/examples/accept-it.sh\n{check}\n",
                                      encoding="utf-8")
    (folder / "NO_REJECT.md").write_text("Nothing to refuse.\n", encoding="utf-8")
    code, data, _ = cli(lane, "freeze", ticket)
    assert code == 0, data
    return lane


def finish(cli, lane: Path, ticket: str, files: dict[str, str], commit: bool = True) -> dict:
    """Write the change, verify it to a pass, and commit it in the lane."""
    for name, text in files.items():
        (lane / name).write_text(text, encoding="utf-8")
    code, data, _ = cli(lane, "verify", ticket, "--session", ticket, *TIMEOUT)
    assert code == 0 and data["verdict"] == "pass", data
    if commit:
        git(lane, "add", "-A")
        git(lane, "commit", "-q", "-m", f"feat: {ticket}")
    return data


def land(cli, lane: Path, ticket: str) -> tuple[int, dict]:
    code, data, _ = cli(lane, "land", ticket, "--session", ticket, *TIMEOUT)
    return code, data


def record(project: Path, ticket: str) -> dict:
    return json.loads((project / ".factory" / "runs" / f"{ticket}.json").read_text(encoding="utf-8"))


def results(evidence: list[dict]) -> dict[str, str]:
    return {entry["check"]: entry["result"] for entry in evidence}


def settled(project: Path) -> bool:
    """No merge in progress and nothing changed outside .factory/."""
    status = [line for line in git(project, "status", "--porcelain").splitlines() if ".factory/" not in line]
    return not (project / ".git" / "MERGE_HEAD").exists() and not status


def test_seal_in_a_lane_lands_with_a_merge_commit_and_only_then_is_done(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    tip, head = git(project, "rev-parse", "HEAD"), git(lane, "rev-parse", "HEAD")
    code, data, _ = cli(lane, "seal", "t1", "--session", "t1")
    assert code == 0, data
    assert (data["phase"], data["integrated"], data["land"]["landed"]) == ("done", True, True)
    assert git(project, "rev-parse", "HEAD^1", "HEAD^2").split() == [tip, head]
    assert data["land"]["merge"] == git(project, "rev-parse", "HEAD")
    assert results(data["land"]["evidence"])["regress t1/examples/accept-it.sh"] == "pass"
    assert (project / "value.txt").read_text(encoding="utf-8") == "new\n"
    body = git(project, "log", "-1", "--format=%b").splitlines()
    assert body[0].startswith("Factory-Verify: pass ") and len(body[0].split()[-1]) == 12
    assert body[1] == "Factory-Feature: none" and body == data["land"]["trailers"]
    events = [entry["event"] for entry in record(project, "t1")["history"]]
    assert events[-5:] == ["report", "landed", "advanced", "advanced", "released"]
    assert settled(project)


def test_a_conflict_parks_the_lane_and_leaves_the_integration_branch_alone(cli, project: Path):
    integration(cli, project)
    one = start(cli, project, "t1", "grep -qx one a.txt")
    two = start(cli, project, "t2", "grep -qx two a.txt")
    finish(cli, one, "t1", {"a.txt": "one\n"})
    finish(cli, two, "t2", {"a.txt": "two\n"})
    assert land(cli, one, "t1")[1]["phase"] == "done"
    tip = git(project, "rev-parse", "HEAD")
    code, data = land(cli, two, "t2")
    assert code == 0, data
    assert (data["landed"], data["phase"], data["conflicts"]) == (False, "parked", ["a.txt"])
    assert "a.txt" in data["question"]
    assert git(project, "rev-parse", "HEAD") == tip
    assert (project / "a.txt").read_text(encoding="utf-8") == "one\n"
    assert settled(project)


def test_a_conflict_on_a_ticket_whose_id_spells_or_still_parks(cli, project: Path):
    integration(cli, project)
    one = start(cli, project, "t1", "grep -qx one a.txt")
    two = start(cli, project, "OR-12", "grep -qx two a.txt")
    finish(cli, one, "t1", {"a.txt": "one\n"})
    finish(cli, two, "OR-12", {"a.txt": "two\n"})
    assert land(cli, one, "t1")[1]["phase"] == "done"
    code, data = land(cli, two, "OR-12")
    assert (code, data["landed"], data["phase"]) == (0, False, "parked"), data
    assert settled(project)


def test_a_break_only_the_merge_shows_sends_the_run_back_to_build(cli, project: Path):
    integration(cli, project)
    one = start(cli, project, "t1", "cmp -s a.txt b.txt")
    two = start(cli, project, "t2", "grep -qx 2 a.txt")
    finish(cli, one, "t1", {"b.txt": "1\n"})
    assert land(cli, one, "t1")[1]["phase"] == "done"
    verified = finish(cli, two, "t2", {"a.txt": "2\n"})
    assert results(verified["evidence"])["regress t1"] == "skipped"  # landed after this lane was cut
    tip = git(project, "rev-parse", "HEAD")
    code, data = land(cli, two, "t2")
    assert code == 0, data
    assert (data["landed"], data["phase"]) == (False, "build")
    assert results(data["evidence"])["regress t1/examples/accept-it.sh"] == "fail"
    assert record(project, "t2")["attempts"] == 1
    assert "git merge dev" in data["next_step"]
    assert git(project, "rev-parse", "HEAD") == tip
    assert settled(project)


def test_a_feature_the_merge_breaks_is_caught_on_the_merged_tree(cli, project: Path):
    integration(cli, project)
    code, data, _ = cli(project, "feature", "add", "f1", "--title", "b mirrors a", "--status", "in_progress",
                        "--test", "test ! -f b.txt || cmp -s a.txt b.txt", "--file", "a.txt", "--file", "b.txt")
    assert code == 0, data
    one = start(cli, project, "t1", "test -f b.txt")
    two = start(cli, project, "t2", "grep -qx 2 a.txt")
    finish(cli, one, "t1", {"b.txt": "1\n"})
    verified = finish(cli, two, "t2", {"a.txt": "2\n"})
    assert results(verified["evidence"])["feature f1"] == "skipped"  # in progress when t2 was verified
    assert land(cli, one, "t1")[1]["phase"] == "done"
    assert cli(project, "feature", "update", "f1", "--status", "verified")[0] == 0
    code, stale = land(cli, two, "t2")
    assert code == 1 and stale["error"]["code"] == "unbound_verdict", stale
    assert settled(project)
    # This lane alone has no mirror. Only the merged tree contains both files.
    code, fresh, _ = cli(two, "verify", "t2", "--session", "t2", *TIMEOUT)
    assert code == 0 and fresh["verdict"] == "pass", fresh
    assert results(fresh["evidence"])["feature f1"] == "pass"
    code, data = land(cli, two, "t2")
    assert code == 0, data
    assert (data["landed"], data["phase"]) == (False, "build")
    assert results(data["evidence"])["feature f1"] == "fail"
    assert settled(project)


def test_a_lane_run_cannot_reach_done_without_landing(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    for where in (lane, project):
        code, data, _ = cli(where, "run", "advance", "t1", "report", "--session", "t1")
        assert code == 1 and data["error"]["code"] == "not_landed", data
    assert record(project, "t1")["phase"] == "integrate"


def test_land_refuses_an_uncommitted_or_empty_lane(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"}, commit=False)
    code, data = land(cli, lane, "t1")
    assert code == 1 and data["error"]["code"] == "lane_dirty"
    assert all(part in data["error"]["message"] for part in ("value.txt", "only authorized", "Preserve unrelated"))
    (lane / "value.txt").unlink()
    code, data = land(cli, lane, "t1")
    assert code == 1 and data["error"]["code"] == "nothing_to_land"
    assert git(project, "rev-parse", "HEAD") == git(lane, "rev-parse", "HEAD")


def test_land_aborts_a_merge_a_killed_land_left_and_refuses_a_foreign_one(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    head = git(lane, "rev-parse", "HEAD")
    git(project, "merge", "--no-ff", "--no-commit", head)
    code, data = land(cli, lane, "t1")
    assert code == 1 and data["error"]["code"] == "merge_in_progress"
    journal = project / ".factory" / "cache" / "land.json"
    journal.write_text(json.dumps({"lane_head": head}), encoding="utf-8")
    code, data = land(cli, lane, "t1")
    assert code == 0, data
    assert (data["recovered"], data["landed"], data["phase"]) == (head, True, "done")
    assert not journal.exists() and settled(project)


def test_a_changed_backlog_file_does_not_block_land(cli, project: Path):
    integration(cli, project)
    (project / "backlog").mkdir()
    (project / "backlog" / "q1.md").write_text("---\nstatus: pr open\n---\n", encoding="utf-8")
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    code, data = land(cli, lane, "t1")
    assert code == 0 and data["landed"] is True, data
    (project / "stray.txt").write_text("x\n", encoding="utf-8")
    lane2 = start(cli, project, "t2", "grep -qx two two.txt")
    finish(cli, lane2, "t2", {"two.txt": "two\n"})
    code, data = land(cli, lane2, "t2")
    assert code == 1 and data["error"]["code"] == "integration_dirty", data
    assert "Preserve unrelated edits" in data["error"]["message"]
    assert (project / "stray.txt").read_text(encoding="utf-8") == "x\n"


def test_only_ticket_files_directly_in_the_queue_folder_are_exempt(cli, project: Path):
    integration(cli, project)
    nested = project / "backlog" / "notes"
    nested.mkdir(parents=True)
    (nested / "x.md").write_text("not a ticket file of the queue\n", encoding="utf-8")
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    code, data = land(cli, lane, "t1")
    assert code == 1 and data["error"]["code"] == "integration_dirty", data
    (nested / "x.md").unlink()
    (project / "backlog" / "helper.txt").write_text("x\n", encoding="utf-8")
    code, data = land(cli, lane, "t1")
    assert code == 1 and data["error"]["code"] == "integration_dirty", data


def test_with_the_lane_gone_each_refusal_names_the_one_step_that_works(cli, project: Path):
    """The work is committed and the lane was tidied away. On dev, land asks for a checkout of the run's branch, not for a
    switch that would take dev away; on the run's branch in the main checkout, only a worktree of dev helps."""
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    git(project, "worktree", "remove", "--force", str(lane))
    code, data = land(cli, project, "t1")
    assert (code, data["error"]["code"]) == (1, "not_a_lane"), data
    assert "worktree add" in data["error"]["message"] and "factory/t1" in data["error"]["message"]
    assert cli(project, "begin", "t1", "--session", "t1")[1]["branch"] == "factory/t1"
    code, data = land(cli, project, "t1")
    assert (code, data["error"]["code"]) == (1, "no_integration_checkout"), data
    assert "git worktree add <path> dev" in data["error"]["message"] and "switch the main checkout" not in data["error"]["message"]
    git(project, "worktree", "add", "-q", str(project.parent / "trunk"), "dev")
    code, data = land(cli, project, "t1")
    assert (code, data["landed"], data["phase"]) == (0, True, "done"), data


def test_land_on_another_runs_branch_names_the_step_as_verify_and_seal_do(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    other = start(cli, project, "t2", "grep -qx 2 a.txt")
    code, data, _ = cli(other, "land", "t1", "--session", "t1", *TIMEOUT)
    assert (code, data["error"]["code"]) == (1, "wrong_branch") and f"cd {lane.resolve()}," in data["error"]["message"], data


def test_expect_merge_seal_refuses_a_moved_tip_until_the_pair_is_renewed(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    head, tip = git(lane, "rev-parse", "HEAD"), git(project, "rev-parse", "HEAD")
    seal = ("seal", "t1", "--session", "t1", "--expect-merge", "factory/t1", head, "dev")
    before = record(project, "t1")
    git(project, "commit", "-q", "--allow-empty", "-m", "advance dev")
    moved = git(project, "rev-parse", "HEAD")
    code, data, _ = cli(lane, *seal, tip)
    assert code == 1 and data["error"]["code"] == "merge_scope_changed", data
    assert record(project, "t1") == before and settled(project)
    assert git(project, "rev-parse", "dev", "factory/t1").split() == [moved, head]
    assert not (project / ".factory/cache/land.json").exists()

    code, data, _ = cli(lane, *seal, moved)
    assert code == 0 and data["phase"] == "done" and data["integrated"], data
    assert git(project, "rev-parse", "HEAD^1", "HEAD^2").split() == [moved, head]
    assert results(data["land"]["evidence"])["regress t1/examples/accept-it.sh"] == "pass"


def test_expect_merge_land_requires_both_branch_names_and_full_current_commits(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    old, tip = git(lane, "rev-parse", "HEAD"), git(project, "rev-parse", "HEAD")
    git(lane, "commit", "-q", "--allow-empty", "-m", "same verified patch, new commit")
    head = git(lane, "rev-parse", "HEAD")
    before = record(project, "t1")
    for pair in (("factory/t1", old, "dev", tip), ("factory/other", head, "dev", tip),
                 ("factory/t1", head, "other", tip), ("factory/t1", head[:12], "dev", tip),
                 ("factory/t1", head, "dev", tip[:12])):
        code, data, _ = cli(lane, "land", "t1", "--session", "t1", "--expect-merge", *pair)
        assert code == 1 and data["error"]["code"] == "merge_scope_changed", (pair, data)
        assert record(project, "t1") == before and settled(project)
        assert git(project, "rev-parse", "dev", "factory/t1").split() == [tip, head]
    code, data = land(cli, lane, "t1")
    assert code == 0 and data["landed"] and data["phase"] == "done", data
    assert git(project, "rev-parse", "HEAD^1", "HEAD^2").split() == [tip, head]


def test_expect_merge_land_still_checks_the_merged_tree(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "cmp -s a.txt b.txt")
    finish(cli, lane, "t1", {"b.txt": "1\n"})
    (project / "a.txt").write_text("2\n", encoding="utf-8")
    git(project, "commit", "-q", "-m", "change a", "--", "a.txt")
    head, tip = git(lane, "rev-parse", "HEAD"), git(project, "rev-parse", "HEAD")
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", *TIMEOUT, "--expect-merge", "factory/t1", head, "dev", tip)
    assert code == 0 and (data["landed"], data["phase"]) == (False, "build"), data
    assert results(data["evidence"])["regress t1/examples/accept-it.sh"] == "fail"
    assert git(project, "rev-parse", "HEAD") == tip and settled(project)
    assert "fresh approval" in data["next_step"]


def test_expect_merge_cannot_approve_or_request_remote_or_unattended_landing(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    head, tip = git(lane, "rev-parse", "HEAD"), git(project, "rev-parse", "HEAD")
    before = record(project, "t1")
    unattended = {"FACTORY_UNATTENDED": "1", "CLAUDE_CODE_SESSION_ID": "alone"}
    for command, env in ((("land", "t1", "--approve"), None), (("land", "t1", "--session", "t1", "--remote"), None),
                         (("land", "t1", "--session", "t1"), unattended), (("seal", "t1", "--session", "t1"), unattended)):
        code, data, _ = cli(lane, *command, "--expect-merge", "factory/t1", head, "dev", tip, env=env)
        assert code == 1 and "--expect-merge" in data["error"]["message"], (command, data)
        assert record(project, "t1") == before and settled(project)
        assert git(project, "rev-parse", "dev", "factory/t1").split() == [tip, head]


@pytest.mark.parametrize("changed", ["extra.txt", "value.txt", "a.txt"])
def test_merged_example_cannot_commit_an_unreviewed_file(cli, project: Path, changed):
    integration(cli, project)
    check = ("grep -qx new value.txt || exit 1\n"
             "if git rev-parse -q --verify MERGE_HEAD >/dev/null; then "
             f"echo generated > {changed} && git add {changed}; fi")
    lane = start(cli, project, "t1", check)
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    tip = git(project, "rev-parse", "HEAD")
    code, data = land(cli, lane, "t1")
    assert code == 1 and data["error"]["code"] == "tree_changed", data
    assert git(project, "rev-parse", "HEAD") == tip and settled(project)
    assert record(project, "t1")["phase"] == "integrate"


@pytest.mark.parametrize("result", [0, 1])
def test_expect_merge_rechecks_the_pair_after_running_examples(cli, project: Path, result):
    integration(cli, project)
    check = ("grep -qx new value.txt || exit 1\n"
             "if git rev-parse -q --verify MERGE_HEAD >/dev/null; then "
             f"git -C ../lane-t1 commit -q --allow-empty -m later && exit {result}; fi")
    lane = start(cli, project, "t1", check)
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    head, tip = git(lane, "rev-parse", "HEAD"), git(project, "rev-parse", "HEAD")
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", "--expect-merge", "factory/t1", head, "dev", tip)
    assert code == 1 and data["error"]["code"] == "merge_scope_changed", data
    assert git(lane, "rev-parse", "HEAD^") == head
    assert git(project, "rev-parse", "HEAD") == tip and settled(project)
    assert record(project, "t1")["phase"] == "integrate"


def test_expect_merge_respects_another_marked_session(cli, project: Path):
    from test_unattended_session import mark

    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    head, tip = git(lane, "rev-parse", "HEAD"), git(project, "rev-parse", "HEAD")
    before = record(project, "t1")
    mark(cli, project)
    code, data, _ = cli(lane, "seal", "t1", "--session", "t1", "--expect-merge", "factory/t1", head, "dev", tip)
    assert code == 1 and data["error"]["code"] == "merge_scope_changed", data
    assert record(project, "t1") == before and settled(project)
    assert git(project, "rev-parse", "dev", "factory/t1").split() == [tip, head]


def test_expect_merge_never_refreshes_a_remote_or_accepts_two_scopes(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    head, tip = git(lane, "rev-parse", "HEAD"), git(project, "rev-parse", "HEAD")
    before = record(project, "t1")
    pair = ("--expect-merge", "factory/t1", head, "dev", tip)
    code, data, _ = cli(lane, "seal", "t1", "--session", "t1", *pair, *pair)
    assert code == 1 and data["error"]["code"] == "merge_scope_changed", data
    git(project, "remote", "add", "origin", str(project.parent / "absent"))
    code, data, _ = cli(lane, "seal", "t1", "--session", "t1", *pair)
    assert code == 1 and data["error"]["code"] == "merge_scope_changed", data
    assert record(project, "t1") == before and settled(project)
    assert not Path(git(lane, "rev-parse", "--absolute-git-dir"), "FETCH_HEAD").exists()
    assert git(project, "rev-parse", "dev", "factory/t1").split() == [tip, head]


def test_expect_merge_conflict_parks_for_a_fresh_pair(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx one a.txt")
    finish(cli, lane, "t1", {"a.txt": "one\n"})
    (project / "a.txt").write_text("two\n", encoding="utf-8")
    git(project, "commit", "-q", "-m", "concurrent work", "--", "a.txt")
    head, tip = git(lane, "rev-parse", "HEAD"), git(project, "rev-parse", "HEAD")
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", "--expect-merge", "factory/t1", head, "dev", tip)
    assert code == 0 and data["phase"] == "parked" and not data["landed"], data
    assert "fresh approval" in data["question"]
    assert git(project, "rev-parse", "dev", "factory/t1").split() == [tip, head]
    assert settled(project)
