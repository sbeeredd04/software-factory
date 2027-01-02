"""Review findings block only when a fresh reviewer's command reproduces (pending director sign-off)."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import git
from factory_cli import facts, findings, verify_brief
from factory_cli.common import Context, FactoryError
from test_assumed import UNATTENDED
from test_land import TIMEOUT, integration, record, start

CHECK = "python3 -m pytest -q review/value.py"
VALUE_TEST = ("from pathlib import Path\n\n\ndef test_value_is_not_bad():\n"
              "    path = Path('value.txt')\n    assert not path.exists() or path.read_text() != 'bad\\n'\n")


def verified(cli, project: Path, files: dict[str, str]) -> Path:
    """A lane whose change verified to a pass (phase integrate). review/value.py holds a rule that no runner collects, so the
    suite does not see it broken."""
    integration(cli, project)
    for folder in ("review", "tests"):
        (project / folder).mkdir()
    (project / "review" / "value.py").write_text(VALUE_TEST, encoding="utf-8")
    (project / "tests" / "test_red.py").write_text("def test_red():\n    assert False\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "value test")
    lane = start(cli, project, "t1", "test -s value.txt")
    for name, text in files.items():
        (lane / name).write_text(text, encoding="utf-8")
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and data["verdict"] == "pass", data
    return lane


def add(cli, lane: Path, command: str, session: str = "reviewer") -> tuple[int, dict]:
    code, data, _ = cli(lane, "finding", "add", "t1", "--session", session, "--command", command,
                        "--claim", "value.txt must not be bad", *TIMEOUT)
    return code, data


def settle(cli, lane: Path, session: str = "t1") -> tuple[int, dict]:
    return cli(lane, "review", "t1", "--session", session, *TIMEOUT)[:2]


def reviewed(cli, lane: Path, *commands: str) -> dict:
    """What factory review makes of these commands, each filed and proven before."""
    for command in commands:
        code, data = add(cli, lane, command)
        assert code == 0 and (data["finding"]["status"], data["phase"]) == ("proven", "integrate"), data
    code, data = settle(cli, lane)
    assert code == 0, data
    return {"statuses": [finding["status"] for finding in data["findings"]], **data}


def test_the_author_cannot_file_a_finding(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    code, data = add(cli, lane, CHECK, session="t1")
    assert code == 1 and data["error"]["code"] == "not_fresh", data


def test_a_reproduced_finding_reopens_the_run_and_verify_reruns_it(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    attempts = record(project, "t1")["attempts"]
    data = reviewed(cli, lane, CHECK)
    assert (data["statuses"], data["phase"]) == (["blocking"], "build") and "repair all of it" in data["next_step"], data
    assert record(project, "t1")["attempts"] == attempts
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and data["verdict"] == "fail", data
    assert {e["check"]: e["result"] for e in data["evidence"]}["finding 1"] == "fail"
    (lane / "value.txt").write_text("good\n", encoding="utf-8")
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and data["verdict"] == "pass", data
    assert {e["check"]: e["result"] for e in data["evidence"]}["finding 1"] == "pass"


def test_a_finding_that_does_not_reproduce_is_logged_not_blocking(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "good\n"})
    code, data = add(cli, lane, CHECK)
    assert code == 0 and (data["finding"]["status"], data["phase"]) == ("unreproduced", "integrate"), data
    listed = cli(lane, "finding", "list", "t1")[1]["findings"]
    assert [f["status"] for f in listed] == ["unreproduced"]
    assert (reviewed(cli, lane)["statuses"], record(project, "t1")["phase"]) == ([], "integrate")


def test_a_failure_the_base_shares_is_pre_existing(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "good\n"})
    data = reviewed(cli, lane, "python3 -m pytest -q tests/test_red.py")
    assert (data["statuses"], data["phase"]) == (["pre-existing"], "integrate") and "nothing holds up the run" in data["next_step"], data
    findings.refuse_open(record(project, "t1"))


def test_a_fault_of_something_new_blocks(cli, project: Path, tmp_path: Path):
    """Its test fails on the base as well, where the new thing is missing. All 14 findings of the lab that could be run again and had
    counted as pre-existing were of this kind (H104)."""
    lane = verified(cli, project, {"value.txt": "bad\n"})
    test = tmp_path / "test_value.py"
    test.write_text("from pathlib import Path\n\n\ndef test_value():\n    assert Path('value.txt').read_text() != 'bad\\n'\n", encoding="utf-8")
    data = reviewed(cli, lane, f"python3 -m pytest -q {test}")
    assert (data["statuses"], data["phase"]) == (["blocking"], "build"), data


UNITTEST = '''F
======================================================================
FAIL: test_total (test_sums.Sums.test_total)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/x/test_sums.py", line {line}, in test_total
    self.assertEqual(total(2), 5)
AssertionError: {got} != 5

----------------------------------------------------------------------
Ran {ran} tests in 0.00{ran}s

FAILED (failures=1)
'''
JEST = '''FAIL src/sum.test.js
  x adds ({line} ms)
    expect(received).toBe(expected)
    Expected: 5
    Received: {got}
    > {line} |   expect(sum(2)).toBe(5)
      at Object.toBe (src/sum.test.js:{line}:3)
Tests:       1 failed, {ran} passed
'''
GO = '--- FAIL: TestSum (0.0{line}s)\n    sum_test.go:{line}: got {got}, want 5\nFAIL\nFAIL\texample.com/sum\t0.00{ran}s\n'


@pytest.mark.parametrize("shown", [UNITTEST, JEST, GO])
def test_the_same_fault_is_told_from_another(shown: str):
    first, again, other = ({"result": "fail", "code": 1, "output": shown.format(line=line, ran=ran, got=got)}
                           for line, ran, got in ((7, 2, 4), (9, 3, 4), (7, 2, 6)))
    filed = {"why": findings._reasons(first)}
    assert (findings.on_old_code(filed, again), findings.on_old_code(filed, other)) == ("pre-existing", "blocking")


@pytest.mark.parametrize("status, says", [("blocking", "fix it and run factory verify t1"), ("proven", "run factory review t1")])
def test_land_refuses_an_open_finding_newer_than_the_last_pass(status: str, says: str):
    history = [{"event": "verdict", "detail": {"verdict": "pass"}},
               {"event": "finding", "detail": {"n": 1, "status": status}}]
    with pytest.raises(FactoryError, match=says) as caught:
        findings.refuse_open({"ticket": "t1", "history": history})
    assert caught.value.code == "open_finding"
    findings.refuse_open({"ticket": "t1", "history": list(reversed(history))})


def test_a_finding_before_the_pass_is_refused(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    assert reviewed(cli, lane, CHECK)["phase"] == "build"
    code, data = add(cli, lane, CHECK, session="other-reviewer")
    assert code == 1 and data["error"]["code"] == "wrong_phase", data


def test_nothing_more_is_filed_once_the_author_went_on(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    (lane / "value.txt").write_text("good\n", encoding="utf-8")
    code, data = add(cli, lane, CHECK)
    assert code == 1 and data["error"]["code"] == "patch_changed", data


def test_a_finding_gives_way_to_what_the_director_ruled_since(cli, project: Path):
    """Two reviews had asked for opposite things, and the run could never pass (H101)."""
    lane = verified(cli, project, {"value.txt": "bad\n"})
    assert reviewed(cli, lane, CHECK)["phase"] == "build"
    failed = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)[1]
    assert failed["verdict"] == "fail" and "factory retire t1 --finding 1 --entry ID --session t1" in failed["brief"]
    assert cli(lane, "intent", "append", "--type", "decision", "--source", "prompt", "--text", "A bad value is allowed")[0] == 0
    code, said, _ = cli(lane, "retire", "t1", "--finding", "1", "--entry", "I1", "--session", "t1")
    assert code == 0 and (said["holds_instead"], said["next_step"]) == ("A bad value is allowed", "factory verify t1 --session t1"), said
    data = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)[1]
    assert data["verdict"] == "pass", data
    assert [e["detail"] for e in data["evidence"] if e["check"] == "finding 1"] == ["retired: I1 holds instead"]
    assert data["overturned"][0] == "finding 1 of a review no longer holds (value.txt must not be bad): A bad value is allowed (I1)"


def withdraw(cli, lane: Path, session: str, why: str = "it asks for the old wording", number: str = "1", **more) -> tuple[int, dict]:
    return cli(lane, "finding", "withdraw", "t1", "--finding", number, "--session", session, "--why", why, **more)[:2]


def test_another_reviewer_takes_a_finding_back(cli, project: Path):
    """Three runs ended at a test that the right repair fails: twice it held an example that the builder had put right in the README
    (H107)."""
    lane = verified(cli, project, {"value.txt": "bad\n"})
    assert reviewed(cli, lane, CHECK)["phase"] == "build"
    failed = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)[1]
    assert failed["verdict"] == "fail" and "one more fresh factory:reviewer with `finding` 1" in failed["brief"], failed["brief"]
    assert [withdraw(cli, lane, session)[1]["error"]["code"] for session in ("t1", "reviewer")] == ["not_fresh", "not_fresh"]
    code, data = withdraw(cli, lane, "second")
    assert code == 0 and (data["finding"], data["withdrawn"]) == (1, "it asks for the old wording"), data
    data = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)[1]
    assert data["verdict"] == "pass", data
    assert [e["detail"] for e in data["evidence"] if e["check"] == "finding 1"] == ["taken back by another reviewer: it asks for the old wording"]
    assert data["overturned"][0] == "another reviewer took back finding 1 of a review (value.txt must not be bad): it asks for the old wording"


def test_a_struck_withdrawal_counts_again_whatever_a_third_reviewer_says(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    reviewed(cli, lane, CHECK)
    assert withdraw(cli, lane, "second")[0] == 0
    assert cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)[1]["verdict"] == "pass"
    code, data, _ = cli(lane, "strike", "t1", "1", "--session", "t1", stdin="A bad value stays a fault\n")
    assert code == 0 and "finding 1" in str(data["struck"]), data
    assert cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)[1]["verdict"] == "fail"
    code, data = withdraw(cli, lane, "third", "said in other words")
    assert code == 1 and data["error"]["code"] == "no_ruling", data


def test_only_an_open_finding_of_a_run_at_work_is_taken_back(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    assert withdraw(cli, lane, "second")[1]["error"]["code"] == "not_found"
    reviewed(cli, lane, CHECK)
    assert withdraw(cli, lane, "second", " ")[1]["error"]["code"] == "invalid_text"
    code, data = withdraw(cli, lane, "second", env=UNATTENDED)  # nobody has to be there for it
    assert code == 0, data
    assert withdraw(cli, lane, "third")[1]["error"]["code"] == "not_found"


def test_an_unattended_run_learns_who_can_take_a_finding_back(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    reviewed(cli, lane, CHECK)
    brief = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT, env=UNATTENDED)[1]["brief"]
    assert "with `finding` 1" in brief and "factory retire" not in brief, brief


def test_a_finding_gives_way_to_nothing_else(cli, project: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    assert cli(lane, "retire", "t1", "--finding", "1", "--entry", "I1", "--session", "t1")[1]["error"]["code"] == "not_found"
    add(cli, lane, CHECK)
    assert cli(lane, "retire", "t1", "--finding", "1", "--entry", "I1", "--session", "t1")[1]["error"]["code"] == "no_ruling"
    code, data, _ = cli(lane, "retire", "t1", "--finding", "1", "--entry", "I1", "--session", "t1", env=UNATTENDED)
    assert code == 1 and data["error"]["code"] == "attended_only", data


@pytest.mark.parametrize("command, taken", [
    ("python3 -B -m pytest -p no:cacheprovider -q /tmp/r/test_x.py", True), ("python3 -W error -B -m unittest x", True),
    ("python3 -B -c 'assert False'", False), ("cd x && python3 -m pytest", False)])
def test_flags_of_the_interpreter_do_not_hide_the_runner(command: str, taken: bool):
    assert facts.recognised(command) is taken


def test_a_finding_keeps_the_test_it_was_filed_with(cli, project: Path, tmp_path: Path):
    """The reviewer's test lies in a temporary folder. Gone or changed, it used to be inconclusive, and the run passed unrepaired."""
    lane = verified(cli, project, {"value.txt": "bad\n"})
    test = tmp_path / "review" / "test_value.py"
    test.parent.mkdir()
    test.write_text(VALUE_TEST, encoding="utf-8")
    assert reviewed(cli, lane, f"python3 -m pytest -q {test}")["statuses"] == ["blocking"]
    for spoil in (test.unlink, lambda: test.write_text("def test_nothing():\n    pass\n", encoding="utf-8")):
        spoil()
        data = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)[1]
        assert {e["check"]: e["result"] for e in data["evidence"]}["finding 1"] == "fail", data


def discovery_command(folder: Path) -> str:
    return f"python3 -B -m unittest discover -s '{folder}' -p test_example.py"


def file_discovery(cli, lane: Path, test: Path, assertion: str) -> None:
    test.parent.mkdir()
    test.write_text("import unittest\nfrom pathlib import Path\n\nclass Example(unittest.TestCase):\n"
                    f"    def test_value(self):\n        {assertion}\n", encoding="utf-8")
    code, data = add(cli, lane, discovery_command(test.parent))
    assert code == 0 and data["finding"]["status"] == "proven" and "AssertionError" in data["finding"]["change"], data
    listed = cli(lane, "finding", "list", "t1")[1]["findings"]
    assert listed == [data["finding"]] and "required_count" not in listed[0] and "discovery" not in listed[0]
    test.unlink()
    test.parent.rmdir()


def test_discovery_replays_the_filed_test_after_the_folder_is_gone(cli, project: Path, tmp_path: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    test = tmp_path / "review :: trial" / "test_example.py"
    file_discovery(cli, lane, test, "self.assertNotEqual(Path('value.txt').read_text().strip(), 'bad')")
    assert reviewed(cli, lane)["statuses"] == ["blocking"]
    assert not test.parent.exists()
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and data["verdict"] == "fail", data
    finding, = [e for e in data["evidence"] if e["check"] == "finding 1"]
    assert finding["result"] == "fail" and "AssertionError" in finding["detail"], finding
    assert not test.parent.exists()

    test.parent.mkdir()
    sentinel = "raise RuntimeError('new owner')\n"
    test.write_text(sentinel, encoding="utf-8")
    (lane / "value.txt").write_text("good\n", encoding="utf-8")
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and data["verdict"] == "pass", data
    finding, = [e for e in data["evidence"] if e["check"] == "finding 1"]
    assert finding["result"] == "pass" and "Ran 1 test" in finding["detail"], finding
    assert list(test.parent.iterdir()) == [test] and test.read_text(encoding="utf-8") == sentinel


def test_discovery_recognises_the_same_fault_on_old_code_after_cleanup(cli, project: Path, tmp_path: Path):
    lane = verified(cli, project, {"value.txt": "good\n"})
    test = tmp_path / "review" / "test_example.py"
    file_discovery(cli, lane, test, "self.assertNotEqual(Path('a.txt').read_text().strip(), '1')")
    data = reviewed(cli, lane)
    assert (data["statuses"], data["phase"]) == (["pre-existing"], "integrate"), data
    assert not test.parent.exists()


def test_discovery_refuses_to_keep_only_the_passing_test_above_a_package(cli, project: Path, tmp_path: Path):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    folder = tmp_path / "review"
    package = folder / "pkg"
    package.mkdir(parents=True)
    (package / "__init__.py").touch()
    example = "import unittest\n\nclass Example(unittest.TestCase):\n    def test_value(self):\n        "
    (folder / "test_example.py").write_text(example + "pass\n", encoding="utf-8")
    (package / "test_example.py").write_text(example + "self.fail('nested fault')\n", encoding="utf-8")
    code, data = add(cli, lane, discovery_command(folder))
    assert code != 0 and data["error"]["code"] == "unrepeatable_finding", data
    assert cli(lane, "finding", "list", "t1")[1]["findings"] == []


@pytest.mark.parametrize("other", ["pass", "self.assertNotEqual(value, 'bad')"])
def test_discovery_cannot_pass_by_skipping_the_failing_test(cli, project: Path, tmp_path: Path, other: str):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    folder = tmp_path / "review"
    folder.mkdir()
    (folder / "test_example.py").write_text(f"""import unittest
from pathlib import Path

path = Path('value.txt')
value = path.read_text().strip() if path.exists() else ''

class Example(unittest.TestCase):
    def test_other(self):
        {other}

    @unittest.skipIf(value == 'good', 'skip the original check')
    def test_value(self):
        self.assertNotEqual(value, 'bad')
""", encoding="utf-8")
    assert reviewed(cli, lane, discovery_command(folder))["statuses"] == ["blocking"]
    (lane / "value.txt").write_text("good\n", encoding="utf-8")
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)
    assert code == 0 and data["verdict"] == "fail", data
    assert [e["result"] for e in data["evidence"] if e["check"] == "finding 1"] == ["fail"], data


def test_discovery_never_falls_back_to_a_reused_temp_root(monkeypatch, tmp_path: Path):
    folder, project = tmp_path / "review", tmp_path / "project"
    folder.mkdir()
    project.mkdir()
    ctx = Context(project=project, plugin_root=tmp_path)
    monkeypatch.setattr(findings, "temporary_folders", lambda: [folder.resolve()])
    command = f"python3 -m unittest discover --start-directory={folder} --pattern=test_example.py"
    test = folder / "test_example.py"
    test.write_text("raise AssertionError('original')", encoding="utf-8")
    (folder / "sibling.py").write_text("unrelated", encoding="utf-8")
    files = findings._tests(ctx, command, [])
    assert files == {str(test): test.read_text(encoding="utf-8")}
    with pytest.raises(FactoryError, match="self-contained"):
        findings._capture(ctx, command, {}, {}, 1, [])
    detail = {"n": 1, "command": command, "discovery": str(test)}
    with pytest.raises(FactoryError, match="self-contained"), findings.with_its_tests(ctx, "t1", detail):
        pytest.fail("read a replacement instead of the missing snapshot")


def test_the_kernel_keeps_no_file_of_somebody_else(monkeypatch, tmp_path: Path):
    """It writes the file back later, so it takes none that lies among somebody's own, and none that git has."""
    places = {name: tmp_path / name for name in ("temp", "temp/project", "own")}
    for place in places.values():
        place.mkdir()
        (place / "test_x.py").write_text(place.name, encoding="utf-8")
    project = places["temp/project"]
    git(project, "init", "-q")
    git(project, "add", "test_x.py")
    (project / "test_new.py").write_text("new", encoding="utf-8")
    monkeypatch.setattr(findings, "temporary_folders", lambda: [places["temp"].resolve()])
    command = "python3 -m pytest -q test_new.py " + " ".join(f"{place}/test_x.py::test_y" for place in places.values())
    kept = findings._tests(Context(project=project, plugin_root=tmp_path), command, [])
    assert kept == {str(places["temp"] / "test_x.py"): "temp", "test_new.py": "new"}


def test_a_review_may_put_its_tests_into_the_project(cli, project: Path):
    """Some runners take no test from outside it. The files are no edit of the author's, and they become no part of the change."""
    lane = verified(cli, project, {"value.txt": "bad\n"})
    tests = [lane / "reviewed" / f"test_value_{n}.py" for n in (1, 2)]
    tests[0].parent.mkdir()
    for test in tests:
        test.write_text(VALUE_TEST, encoding="utf-8")
        assert add(cli, lane, f"python3 -m pytest -q reviewed/{test.name}")[1]["finding"]["status"] == "proven"
    for test in tests:
        test.unlink()
    assert reviewed(cli, lane)["statuses"] == ["blocking", "blocking"]
    for text, result in (("bad\n", "fail"), ("good\n", "pass")):
        (lane / "value.txt").write_text(text, encoding="utf-8")
        data = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)[1]
        assert {e["check"]: e["result"] for e in data["evidence"] if e["check"].startswith("finding")} == {"finding 1": result, "finding 2": result}
        assert not any(test.exists() for test in tests)
    assert data["verdict"] == "pass"


@pytest.mark.parametrize("settled", [False, True])
def test_reused_review_paths_do_not_change_the_finding(cli, project, settled):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    test = lane / "check.py"
    test.write_text(VALUE_TEST, encoding="utf-8")
    command = "python3 -B -m pytest -q check.py::test_value_is_not_bad"
    assert add(cli, lane, command)[1]["finding"]["status"] == "proven"
    if settled:
        assert reviewed(cli, lane)["statuses"] == ["blocking"]

    replacement = "def test_value_is_not_bad():\n    assert True\n"
    test.write_text(replacement, encoding="utf-8")
    test.chmod(0o640)
    git(lane, "add", "check.py")
    staged = git(lane, "ls-files", "--stage", "check.py")
    for text, expected in (("bad", "fail"), ("good", "pass")):
        (lane / "value.txt").write_text(text + "\n", encoding="utf-8")
        draft = replacement.replace("True", str(text == "bad"))
        test.write_text(draft, encoding="utf-8")
        data = cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)[1]
        finding, = [item for item in data["evidence"] if item["check"] == "finding 1"]
        assert finding["result"] == data["verdict"] == expected
        assert test.read_text(encoding="utf-8") == draft and test.stat().st_mode & 0o777 == 0o640
        assert git(lane, "ls-files", "--stage", "check.py") == staged


def test_replay_preserves_a_separate_product_edit_and_runner_access(project):
    ctx = Context(project=project, plugin_root=project)
    script = project / "audit.sh"
    script.write_text("replacement")
    script.chmod(0o750)
    product = project / "defaults.json"
    product.write_text("current")
    files = {"defaults.json": "old", "audit.sh": "original"}
    findings.write_json(findings._kept(ctx, "t1", 1), files)
    with findings.with_its_tests(ctx, "t1", {"n": 1, "command": "./audit.sh"}):
        assert product.read_text() == "current"
        assert script.read_text() == "original" and script.stat().st_mode & 0o777 == 0o700
    assert product.read_text() == "current"
    assert script.read_text() == "replacement" and script.stat().st_mode & 0o777 == 0o750


@pytest.mark.parametrize("link", ["parent", "file"])
def test_review_replay_cannot_follow_a_replaced_path(project, tmp_path, link):
    ctx = Context(project=project, plugin_root=project)
    other = tmp_path / "outside"
    other.mkdir()
    target = other / "check.py"
    target.write_text("leave me")
    parent = project / "probe"
    if link == "parent":
        parent.symlink_to(other, target_is_directory=True)
    else:
        parent.mkdir()
        (parent / "check.py").symlink_to(target)
    findings.write_json(findings._kept(ctx, "t1", 1), {"probe/check.py": "original"})
    with pytest.raises(FactoryError, match="Cannot replay"), findings.with_its_tests(
            ctx, "t1", {"n": 1, "command": "python3 -m pytest probe/check.py"}):
        pytest.fail("ran through a replacement link")
    assert target.read_text() == "leave me" and (parent / "check.py").samefile(target)


def test_a_loose_product_named_in_the_command_still_belongs_to_the_change(cli, project):
    lane = verified(cli, project, {"value.txt": "bad\n"})
    assert reviewed(cli, lane, CHECK + " --ignore value.txt")["statuses"] == ["blocking"]
    (lane / "value.txt").write_text("good\n")
    assert cli(lane, "verify", "t1", "--session", "t1", *TIMEOUT)[1]["verdict"] == "pass"


def test_replay_does_not_capture_project_state_or_use_replacements_for_module_names(project):
    ctx = Context(project=project, plugin_root=project)
    (project / "probe.py").write_text("replacement")
    (project / ".factory").mkdir(exist_ok=True)
    state = project / ".factory" / "decision"
    state.write_text("current")
    cmd = "python3 -m pytest --ignore .factory/decision"
    assert ".factory/decision" not in findings._tests(ctx, cmd, [])
    saved = {"probe.py": "original", ".factory/decision": "old"}
    findings.write_json(findings._kept(ctx, "t1", 1), saved)
    for command in ("python3 -m unittest probe.Case.test_value", "python3 -m pytest checks/../probe.py"):
        with findings.with_its_tests(ctx, "t1", {"n": 1, "command": command}):
            assert state.read_text() == "current"
            assert (project / "probe.py").read_text() == "original"
        assert (project / "probe.py").read_text() == "replacement"


def test_the_brief_names_a_finding_that_cannot_be_run():
    evidence = [{"check": "finding 1", "command": "python3 -m pytest -q x.py", "result": "inconclusive", "detail": ""}]
    record = {"phase": "integrate", "tier": "medium", "attempts": 0, "budget": {"max_attempts": 3}, "history": []}
    brief = verify_brief.verdict_brief("t1", "s", "pass", record, evidence)
    assert "nothing shows that it is repaired: finding 1" in brief and "red on the base" not in brief
