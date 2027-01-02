"""factory review: what several fresh reviewers proved about one version, settled in one go (pending director sign-off)."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from conftest import PLUGIN, git
from factory_cli import findings, review, runs, say
from factory_cli.common import Context, FactoryError
from test_findings import CHECK, VALUE_TEST, add, reviewed, settle, verified
from test_land import TIMEOUT, record


@pytest.fixture
def lane(cli, project: Path) -> Path:
    """A verified change of a size that gets fresh reviewers, with a fault."""
    lane = verified(cli, project, {"value.txt": "bad\n"})
    assert cli(lane, "run", "raise-tier", "t1", "medium", "--session", "t1")[0] == 0
    return lane


def verify(cli, lane: Path) -> dict:
    return cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)[1]


def of_findings(data: dict) -> dict[str, str]:
    return {e["check"]: e["result"] for e in data["evidence"] if e["check"].startswith("finding")}


def test_all_that_one_version_shows_comes_back_as_one_repair(cli, lane: Path):
    """The first blocking finding used to send the run back at once. In 170 reviews of the lab 100 further ones, proven like the
    first, were then refused, and of 28 that could still be rerun at the end six held in the finished code (H104)."""
    for n, session in enumerate(("review-ticket", "review-use", "review-before"), 1):
        data = add(cli, lane, CHECK + " -s" * n, session)[1]
        assert (data["finding"]["n"], data["finding"]["status"], data["phase"]) == (n, "proven", "integrate"), data
    assert (lane / "value.txt").read_text() == "bad\n"
    data = reviewed(cli, lane, "python3 -m pytest -q tests/test_red.py")
    assert (data["reviewers"], data["statuses"], data["phase"]) == (4, ["blocking"] * 3 + ["pre-existing"], "build")
    assert data["next_step"].startswith("3 proven faults hold up the run") and (lane / "value.txt").read_text() == "bad\n"
    assert of_findings(verify(cli, lane)) == {f"finding {n}": "fail" for n in (1, 2, 3)}


SLOW = '''import time
from pathlib import Path


def test_it():
    path = Path("value.txt")
    held = path.read_text()
    path.write_text("mine\\n")
    Path(__file__).with_suffix(".running").touch()
    time.sleep(2)
    path.write_text(held)
    assert False
'''


def test_two_reviewers_file_at_the_same_moment(cli, lane: Path, tmp_path: Path):
    """The first one's test has written over a file of the change when the second one files. It would find another patch, and the kernel
    would put back what that test had just written."""
    first, second = tests = [tmp_path / f"test_{name}.py" for name in ("first", "second")]
    for test in tests:
        test.write_text(SLOW, encoding="utf-8")
    with ThreadPoolExecutor() as pool:
        filing = pool.submit(add, cli, lane, f"python3 -m pytest -q {first}", "first")
        while not first.with_suffix(".running").exists():
            assert not filing.done(), filing.result()
            time.sleep(0.02)
        filed = [add(cli, lane, f"python3 -m pytest -q {second}", "second")[1], filing.result()[1]]
    assert [data.get("finding", data).get("status") for data in filed] == ["proven"] * 2, filed
    assert (lane / "value.txt").read_text() == "bad\n"
    assert reviewed(cli, lane)["statuses"] == ["blocking"] * 2


def test_a_version_that_nobody_read_is_not_settled(cli, lane: Path):
    code, data = settle(cli, lane)
    assert code == 1 and data["error"]["code"] == "not_reviewed", data


def test_a_delayed_review_only_counts_on_the_tree_it_read(cli, lane: Path, project: Path, tmp_path: Path):
    (lane / "value.txt").write_text("good\n", encoding="utf-8")
    old = verify(cli, lane)["review_tree"]
    (lane / "value.txt").write_text("bad\n", encoding="utf-8")
    current = verify(cli, lane)["review_tree"]
    assert git(lane, "show", f"{old}:value.txt") == "good"
    assert git(lane, "show", f"{current}:value.txt") == "bad"
    before = record(project, "t1")
    probe = tmp_path / "test_probe.py"
    probe.write_text("from pathlib import Path\nPath(__file__).with_suffix('.ran').touch()\n", encoding="utf-8")
    for verb, args in [("done", []), ("add", ["--claim", "old value", "--command", f"python3 -m pytest -q {probe}"])]:
        code, data, _ = cli(lane, "finding", verb, "t1", "--session", "late", "--tree", old, *args)
        assert code == 1 and data["error"]["code"] == "stale_review", data
    assert not probe.with_suffix(".ran").exists()
    for incomplete in ("", current[:12]):
        code, data, _ = cli(lane, "finding", "done", "t1", "--session", "late", "--tree", incomplete)
        assert code == 1 and data["error"]["code"] == "stale_review", data
    assert record(project, "t1") == before
    assert settle(cli, lane)[1]["error"]["code"] == "not_reviewed"
    assert cli(lane, "finding", "done", "t1", "--session", "first", "--tree", current)[0] == 0
    assert cli(lane, "finding", "add", "t1", "--session", "second", "--tree", current, "--command",
               CHECK, "--claim", "bad value", *TIMEOUT)[1]["finding"]["status"] == "proven"
    data = reviewed(cli, lane)
    assert (data["reviewers"], data["statuses"]) == (2, ["blocking"])


@pytest.mark.parametrize("verb", ["done", "add"])
def test_a_new_pass_before_recording_invalidates_the_review(cli, lane: Path, project: Path, monkeypatch, verb: str):
    ctx = Context(project=lane, plugin_root=PLUGIN, home=project)
    (lane / "active.txt").write_text("active\n", encoding="utf-8")
    tree = verify(cli, lane)["review_tree"]
    open_record = runs._open_record

    def after_change(ctx, ticket):
        (lane / "value.txt").write_text("good\n", encoding="utf-8")
        assert verify(cli, lane)["review_tree"] != tree
        return open_record(ctx, ticket)

    monkeypatch.setattr(runs, "_open_record", after_change)
    with pytest.raises(FactoryError) as exc:
        if verb == "done":
            review.done(ctx, "t1", "fresh", tree=tree)
        else:
            findings.add(ctx, "t1", "fresh", CHECK, "bad value", None, tree=tree)
    assert exc.value.code == "stale_review"
    assert settle(cli, lane)[1]["error"]["code"] == "not_reviewed"


def test_a_proven_finding_waits_for_the_builder_and_holds_up_the_seal(cli, lane: Path):
    assert add(cli, lane, CHECK)[0] == 0
    git(lane, "add", "value.txt")
    git(lane, "commit", "-q", "-m", "feat: a value")
    code, resumed, _ = cli(lane, "begin", "t1", "--session", "t1", "--context")
    assert code == 0 and "next_step" not in resumed
    code, data, _ = cli(lane, "seal", "t1", "--session", "t1")
    assert code == 1 and data["error"]["code"] == "open_finding" and "factory review t1" in data["error"]["message"], data


def test_verify_asks_the_old_code_about_what_nobody_settled(cli, lane: Path):
    """The author went on without factory review."""
    for command in (CHECK, "python3 -m pytest -q tests/test_red.py"):
        assert add(cli, lane, command)[1]["finding"]["status"] == "proven"
    for text, result in (("bad\n\n", "pass"), ("bad\n", "fail"), ("good\n", "pass")):
        (lane / "value.txt").write_text(text, encoding="utf-8")
        assert of_findings(verify(cli, lane)) == {"finding 1": result, "finding 2": "skipped"}


def test_a_fault_repaired_without_settling_does_not_come_back(cli, lane: Path):
    """The builder may repair at once and verify. Settled at the end the old code failed for all 16 that were long repaired, and the run
    went back to build once more (H107)."""
    add(cli, lane, CHECK, "first")
    (lane / "value.txt").write_text("good\n", encoding="utf-8")
    assert verify(cli, lane)["verdict"] == "pass"
    assert cli(lane, "finding", "done", "t1", "--session", "second")[0] == 0
    code, data = settle(cli, lane)
    assert code == 0 and (data["phase"], data["findings"]) == ("integrate", []), data


def test_the_next_reviewer_gets_what_changed_since_the_last(cli, lane: Path, project: Path):
    """Another reading of the same version sees the same faults (H105)."""
    ctx = Context(project=lane, plugin_root=project)
    assert review.told(ctx, record(project, "t1"), []) == ("", "the change by a fresh reviewer")
    assert reviewed(cli, lane, CHECK)["phase"] == "build"
    read = review.read(ctx, record(project, "t1"))
    assert git(lane, "show", f"{read}:value.txt") == "bad"
    (lane / "value.txt").write_text("good\n", encoding="utf-8")
    data = verify(cli, lane)
    assert (data["verdict"], data["reviewer"], data["review_since"], data["review_parts"]) == ("pass", "advisory", read, [])
    assert f"one fresh factory:reviewer, given since {read[:12]}" in data["brief"]
    seen = "fresh reviewers proved one fault, now repaired"
    assert review.told(ctx, record(project, "t1"), data["evidence"]) == (seen, "what changed since the last review")
    assert cli(lane, "finding", "done", "t1", "--session", "other")[1] == {"phase": "integrate", "proven": 0, "ticket": "t1"}
    assert review.told(ctx, record(project, "t1"), data["evidence"]) == (seen, "")


def test_a_version_that_git_has_cleaned_up_counts_as_read_by_nobody(cli, lane: Path):
    """No commit holds it."""
    assert reviewed(cli, lane, CHECK)["phase"] == "build"
    git(lane, "prune", "--expire=now")
    (lane / "value.txt").write_text("good\n", encoding="utf-8")
    data = verify(cli, lane)
    assert (data["verdict"], data["reviewer"], data["review_since"], data["review_parts"]) == ("pass", "advisory", "", ["ticket", "use", "before"])


@pytest.mark.parametrize("results, says", [
    ([], "fresh reviewers proved no fault worth holding it up"), (["pass"], "fresh reviewers proved one fault, now repaired"),
    (["pass", "skipped", "pass", "inconclusive"], "fresh reviewers proved 2 faults, now repaired"), (["skipped"], "")])
def test_the_report_calls_repaired_what_the_last_verify_saw_pass(project: Path, results: list[str], says: str):
    """Not one that gave way to a ruling, and not one whose test could not be run."""
    held = {"ticket": "t1", "tier": "medium", "history": [{"event": "reviewed", "detail": {"session": "r"}}]}
    evidence = [{"check": f"finding {n}", "result": result} for n, result in enumerate(results, 1)]
    assert review.told(Context(project=project, plugin_root=PLUGIN), held, evidence)[0] == says


def test_the_report_names_a_reviewers_test_that_could_not_be_run(project: Path):
    evidence = [{"check": "finding 1", "command": "python3 -m pytest -q x.py", "result": "inconclusive"}]
    held = {"ticket": "t1", "tier": "low", "history": [{"event": "verdict", "detail": {"verdict": "pass", "evidence": evidence}}]}
    assert say.checked(Context(project=project, plugin_root=PLUGIN), held)[1] == ["python3 -m pytest -q x.py, a reviewer's test that could not be run"]


def test_a_ruling_ends_a_proven_finding_before_it_is_settled(cli, lane: Path, project: Path):
    assert add(cli, lane, CHECK)[1]["finding"]["status"] == "proven"
    assert cli(lane, "intent", "append", "--type", "decision", "--source", "prompt", "--text", "A bad value is allowed")[0] == 0
    code, data, _ = cli(lane, "retire", "t1", "--finding", "1", "--entry", "I1", "--session", "t1")
    assert (code, data.get("next_step")) == (0, "factory review t1 --session t1"), data
    assert reviewed(cli, lane)["statuses"] == []
    findings.refuse_open(record(project, "t1"))


@pytest.mark.parametrize("ask, parts, says", [
    ("", ["ticket", "use", "before"], "3 fresh factory:reviewer agents at the same time, each given its part (ticket, use, before); when all are done"),
    ("[review]\nside_by_side = false\n", [], "one fresh factory:reviewer; when it is done, factory review t1 --session t1")])
def test_a_project_can_ask_for_one_reviewer(cli, lane: Path, project: Path, ask: str, parts: list[str], says: str):
    with (project / ".factory" / "overrides.toml").open("a", encoding="utf-8") as overrides:
        overrides.write(ask)
    (lane / "value.txt").write_text("good\n", encoding="utf-8")
    data = verify(cli, lane)
    assert (data["reviewer"], data["review_since"], data["review_parts"]) == ("advisory", "", parts) and says in data["brief"], data["brief"]


def test_one_reviewer_where_the_tests_write_over_files(cli, lane: Path):
    """The test of one would change what the other two are reading."""
    (lane / "tests" / "test_writes.py").write_text("from pathlib import Path\n\n\ndef test_it():\n    Path('value.txt').write_text('else\\n')\n", encoding="utf-8")
    data = verify(cli, lane)
    assert (data["verdict"], data["reviewer"], data["review_parts"]) == ("pass", "advisory", []), data


def test_a_change_of_the_documents_needs_no_other_reviewer(cli, lane: Path):
    assert cli(lane, "finding", "done", "t1", "--session", "reviewer")[0] == 0
    (lane / "NOTES.md").write_text("said better\n", encoding="utf-8")
    data = verify(cli, lane)
    assert (data["verdict"], data["reviewer"], data["review_since"], data["review_parts"]) == ("pass", "skipped", "", [])


def test_only_a_fresh_reviewer_says_that_it_has_read_the_change(cli, lane: Path):
    code, data, _ = cli(lane, "finding", "done", "t1", "--session", "t1")
    assert code == 1 and data["error"]["code"] == "not_fresh", data


def test_the_old_code_gets_a_test_that_lay_in_the_project(cli, lane: Path):
    """Its author has deleted it by the time all are settled."""
    test = lane / "review-use" / "test_both.py"
    test.parent.mkdir()
    test.write_text(VALUE_TEST + "\n\ndef test_red():\n    assert False\n", encoding="utf-8")
    both, red = (f"python3 -m pytest -q review-use/test_both.py{name}" for name in ("", "::test_red"))
    for command in (both, red):
        assert add(cli, lane, command)[1]["finding"]["status"] == "proven"
    test.unlink()
    assert reviewed(cli, lane)["statuses"] == ["blocking", "pre-existing"]
    assert not test.exists()


def test_clean_review_preserves_pending_job_advice(cli, lane: Path):
    assert cli(lane, "run", "job", "t1", "--session", "t1", "--job", "external", "--state", "started")[0] == 0
    assert cli(lane, "finding", "done", "t1", "--session", "reviewer")[0] == 0
    result = reviewed(cli, lane)
    assert result["phase"] == "integrate" and not result["findings"]
    step = result["next_step"]
    assert step.index("outstanding job") < step.index("factory seal t1"), step
    assert "required results" in step and "nothing holds up" not in step
