"""What a test run earns: a pass only when a test of the change failed before and passed with it, each changed test file
answered for itself, and a base side on which the tests could run at all."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from conftest import git, run_cli
from factory_cli.verify_run import _tried, _tries
from test_change_runner import INI, PYTEST, begun, change_tests
from test_overturned import write
from test_test_files import opened, verified

NODE = pytest.mark.skipif(shutil.which("node") is None or shutil.which("npm") is None, reason="node and npm are not installed")
PRICE = "def total(items):\n    return sum(items)\n"
TEST_TOTAL = "from price import total\n\n\ndef test_total():\n    assert total([1, 2]) == 3\n"
MEAN = "\n\ndef mean(items):\n    return %s\n"
TEST_MEAN = "import pytest\nfrom price import mean\n\n\n%sdef test_mean():\n    assert mean([1, 3]) == 2\n"
RIGHT, WRONG = "sum(items) / len(items)", "0"


EXAMPLE = ".factory/tickets/t1/examples/accept-mean.py"


def frozen(project: Path, mark: str = "") -> None:
    """A frozen example for t1: mean, tested with pytest."""
    for name, text in ((EXAMPLE, f"# run: python3 -m pytest -q {EXAMPLE}\n" + TEST_MEAN % mark),
                       (".factory/tickets/t1/examples/NO_REJECT.md", "it refuses nothing\n")):
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        (project / name).write_text(text)
    code, data, _ = run_cli(project, "freeze", "t1")
    assert code == 0, data


def detail(data: dict, check: str = "change-test") -> str:
    return " | ".join(entry["detail"] for entry in data["evidence"] if entry["check"] == check)


@pytest.mark.parametrize("mark", ['@pytest.mark.skip(reason="later")\n', "@pytest.mark.xfail\n", "@pytest.mark.skipif(True, reason='x')\n"])
def test_a_new_test_that_is_skipped_or_expected_to_fail_earns_no_pass(project: Path, mark: str):
    """Red on the base for the missing import and green on the change because nothing ran: no test passed with the change."""
    opened(project, PYTEST, {**INI, "price.py": PRICE, "tests/test_price.py": TEST_TOTAL})
    write(project, {"price.py": PRICE + MEAN % WRONG, "tests/test_mean.py": TEST_MEAN % mark})
    data = verified(project)
    assert (data["verdict"], change_tests(data)) == ("fail", [("skipped", f"{PYTEST} tests/test_mean.py")]), data["evidence"]
    assert "no test passed on the change (1 skipped)" in detail(data)


def test_a_new_test_that_passes_beside_a_skipped_one_earns_the_pass_and_the_report_counts_the_skipped(project: Path):
    """The most common right work with a skip in it: one test waits for later, the other shows the change."""
    opened(project, PYTEST, {**INI, "price.py": PRICE, "tests/test_price.py": TEST_TOTAL})
    later = '\n\n@pytest.mark.skip(reason="later")\ndef test_empty():\n    assert mean([]) == 0\n'
    write(project, {"price.py": PRICE + MEAN % RIGHT, "tests/test_mean.py": TEST_MEAN % "" + later})
    data = verified(project)
    assert (data["verdict"], change_tests(data)) == ("pass", [("pass", f"{PYTEST} tests/test_mean.py")]), data["evidence"]
    assert detail(data).endswith("change exit 0, 1 skipped")
    code, sealed, _ = run_cli(project, "seal", "t1", "--session", "s")
    assert code == 0 and "Not checked: 1 test of this change, which was skipped." in sealed["report"]["say"], sealed


def test_a_frozen_example_whose_only_test_is_skipped_fails_and_says_so(project: Path):
    """An example is judged as a change test is: red before for the missing import and green now with nothing run shows nothing."""
    opened(project, PYTEST, {**INI, "price.py": PRICE, "tests/test_price.py": TEST_TOTAL})
    frozen(project, "@pytest.mark.skip\n")
    write(project, {"price.py": PRICE + MEAN % WRONG})
    data = verified(project)
    assert data["verdict"] == "fail" and "no test passed on the change (1 skipped); does not discriminate" in detail(data, EXAMPLE), data["evidence"]


PACKAGE = '{"name": "shop", "version": "1.0.0", "scripts": {%s}}\n'
PLACEHOLDER = '"test": "echo \\"Error: no test specified\\" && exit 1"'
PRICE_JS = "exports.total = (items) => items.reduce((a, b) => a + b, 0)\n"
MEAN_JS = "exports.mean = (items) => %s\n"
TEST_JS = 'const test = require("node:test")\nconst assert = require("node:assert")\nconst { mean } = require("./price.js")\n\ntest("mean", () => { %s })\n'


@NODE
@pytest.mark.parametrize("scripts", [PLACEHOLDER, '"lint": "true"'])
@pytest.mark.parametrize(("mean", "body", "verdict"), [
    ("0", "", "fail"),  # an empty test passes on the old code too
    ("items.reduce((a, b) => a + b, 0) / items.length", "assert.strictEqual(mean([1, 3]), 2)", "pass")])
def test_a_first_test_script_runs_on_the_base_too(project: Path, scripts: str, mean: str, body: str, verdict: str):
    """With package.json put back, npm test ran npm's placeholder there or no script at all: red whatever the test holds, so
    any test earned the pass. The base side keeps the test script of the change, as it keeps the test files."""
    begun(project, {"package.json": PACKAGE % scripts, "price.js": PRICE_JS})
    write(project, {"package.json": PACKAGE % '"test": "node --test"', "price.js": PRICE_JS + MEAN_JS % mean, "price.test.js": TEST_JS % body})
    data = verified(project)
    assert data["verdict"] == verdict, data["evidence"]
    assert [result for result, _command in change_tests(data)] == [{"pass": "pass", "fail": "skipped"}[verdict]], data["evidence"]
    assert (project / "package.json").read_text() == PACKAGE % '"test": "node --test"'


LABEL_JS = 'exports.label = (n) => "item " + n\n'
PLURAL_JS = 'exports.plural = (n) => n + " items"\n'
TEST_PLURAL = ('const test = require("node:test")\nconst assert = require("node:assert")\nconst { plural } = require("./label.js")\n\n'
               'test("plural", () => assert.strictEqual(plural(2), "2 items"))\n')


def two_runners(project: Path, files: dict[str, str]) -> Path:
    """A project that records pytest and node --test and leaves the whole suite out, with a run open on it."""
    write(project, {**INI, **files})
    for args in (("setup",), ("config", "set-checks", "--test", PYTEST, "--test", "node --test"), ("setup", "--commit")):
        assert run_cli(project, *args)[0] == 0
    with (project / ".factory" / "overrides.toml").open("a", encoding="utf-8") as overrides:  # [checks] is the last table
        overrides.write("suite_seconds = 0\n")
    git(project, "commit", "-qam", "chore: leave the whole suite out")  # the director's own setting
    code, data, _ = run_cli(project, "begin", "t1", "--session", "s", "--lane", "fast", "--ask", "a mean and a plural label")
    assert code == 0, data
    return project


@NODE
@pytest.mark.parametrize(("mean", "verdict", "python"), [(WRONG, "fail", "fail"), (RIGHT, "pass", "pass")])
def test_each_changed_test_file_is_answered_by_a_command_of_its_own_language(project: Path, mean: str, verdict: str, python: str):
    """A green node --test, which loads no .py file, stood for a red pytest file of the same change: wrong work passed."""
    two_runners(project, {"price.py": PRICE, "tests/test_price.py": TEST_TOTAL, "web/label.js": LABEL_JS})
    write(project, {"price.py": PRICE + MEAN % mean, "tests/test_mean.py": TEST_MEAN % "",
                    "web/label.js": LABEL_JS + PLURAL_JS, "web/label.test.js": TEST_PLURAL})
    data = verified(project)
    assert (data["verdict"], change_tests(data)) == (verdict, [(python, f"{PYTEST} tests/test_mean.py"), ("pass", "node --test")]), data["evidence"]


@pytest.mark.parametrize(("results", "kept"), [
    ({"aimed": "fail", "whole": "pass"}, ["aimed", "whole"]),  # red on the change stays, whatever another command said
    ({"aimed": "error", "whole": "pass"}, ["aimed", "whole"]),
    ({"aimed": "skipped", "whole": "pass"}, ["whole"]),  # green before too: the second command is the one that shows it
    ({"aimed": "inconclusive", "whole": "pass"}, ["whole"]),
    ({"aimed": "skipped", "whole": "skipped"}, ["aimed", "whole"]),
    ({"aimed": "pass", "whole": "fail"}, ["aimed"]),  # shown by the first: the second is not run for this file
])
def test_a_run_that_is_red_on_the_change_stays_when_another_command_earns_the_pass(results: dict, kept: list[str]):
    found = _tried({"tests/test_a.py": ["aimed", "whole"]}, lambda command: {"command": command, "result": results[command]})
    assert [entry["command"] for entry in found] == kept


@pytest.mark.parametrize(("commands", "tries"), [
    ([PYTEST, "node --test"], {"tests/test_a.py": [f"{PYTEST} tests/test_a.py"], "web/a.test.ts": ["node --test"]}),
    (["node --test"], {"tests/test_a.py": [], "web/a.test.ts": ["node --test"]}),
    (["npx jest", "cargo test"], {"tests/test_a.py": [], "web/a.test.ts": ["npx jest"]}),
    (["npm test"], {"tests/test_a.py": [], "web/a.test.ts": ["npm test"]}),  # its script is node --test
    (["make test"], {"tests/test_a.py": ["make test"], "web/a.test.ts": ["make test"]}),  # nothing says what it runs
    (["node --test && sh tests/run.sh"], {"tests/run.sh": ["node --test && sh tests/run.sh"]}),  # more than its runner
    (["yarn both"], {"tests/run.sh": ["yarn both"]}),
    (["node --test 2>&1"], {"tests/test_a.py": []}),
    (["cd web && npx jest"], {"tests/test_a.py": [], "web/a.test.ts": ["cd web && npx jest"]}),  # a folder first is one runner
])
def test_a_command_stands_only_for_test_files_of_the_language_its_runner_takes(tmp_path: Path, commands: list[str], tries: dict):
    (tmp_path / "package.json").write_text(PACKAGE % '"test": "node --test", "both": "jest && sh tests/run.sh"')
    assert _tries(commands, list(tries), tmp_path) == tries


def test_a_test_that_no_recorded_command_runs_says_whose_step_recording_one_is(project: Path):
    """The fail named set-checks as the way on, and that parks the run on a protected path: the agent's own way is a test
    that a recorded command runs."""
    opened(project, PYTEST, {**INI, "price.py": PRICE, "tests/test_price.py": TEST_TOTAL})
    write(project, {"web/label.js": LABEL_JS + PLURAL_JS, "web/label.test.js": TEST_PLURAL})
    data = verified(project)
    said = detail(data)
    assert data["verdict"] == "fail" and said.startswith("no recorded test command runs web/label.test.js"), data["evidence"]
    assert "is the director's and parks this run" in said and f"a recorded command runs ({PYTEST})" in said, said


def test_a_recorded_command_with_a_pipe_is_red_when_its_runner_is(project: Path):
    """Recorded by an older version, or by hand: the exit code of the pipe was that of tail, so a red suite passed every
    ticket and the report said that the whole test suite passes."""
    write(project, {**INI, "price.py": PRICE, "tests/test_price.py": TEST_TOTAL})
    for args in (("setup",), ("config", "set-checks", "--test", PYTEST)):
        assert run_cli(project, *args)[0] == 0
    overrides = project / ".factory" / "overrides.toml"
    overrides.write_text(overrides.read_text().replace(PYTEST, f"{PYTEST} | tail -3"))
    assert run_cli(project, "setup")[0] == 0
    git(project, "add", "-A")
    git(project, "commit", "-qm", "chore(factory): set up, and show the end of the test run")
    code, data, _ = run_cli(project, "begin", "t1", "--session", "s", "--lane", "fast", "--ask", "add mean, the average of a list")
    assert code == 0, data
    frozen(project)
    write(project, {"price.py": PRICE.replace("sum(items)", "0") + MEAN % RIGHT})
    data = verified(project)
    test = [(entry["result"], entry["command"]) for entry in data["evidence"] if entry["check"] == "test"]
    assert (data["verdict"], test) == ("fail", [("fail", f"{PYTEST} | tail -3")]), data["evidence"]


def test_a_frozen_example_that_fails_on_the_change_shows_the_end_of_its_output(project: Path):
    """As a failing test does: the exit codes alone leave the agent to run the example by hand to see what it said."""
    opened(project, PYTEST, {**INI, "price.py": PRICE, "tests/test_price.py": TEST_TOTAL})
    frozen(project)
    write(project, {"price.py": PRICE + MEAN % WRONG})
    data = verified(project)
    said = detail(data, EXAMPLE)
    assert data["verdict"] == "fail" and said.startswith("fails on the change (base exit 2, change exit 1): "), said
    assert "assert 0 == 2" in said and "1 failed" in said, said


def test_a_check_that_ran_out_of_time_names_what_lifts_the_limit(project: Path):
    """The park only said 'environment', and answering it led to the same park: the evidence and the question name
    --timeout, which is the agent's, and the setting, which is the director's."""
    opened(project, "python3 -c 'import time; time.sleep(30)'", {"price.py": PRICE})
    write(project, {"price.py": PRICE + MEAN % RIGHT})
    code, data, _ = run_cli(project, "verify", "t1", "--session", "s", "--timeout", "1")
    lifts = "a longer limit: factory verify t1 --session s --timeout N, or checks.timeout_seconds"
    assert code == 0 and (data["verdict"], data["phase"]) == ("environment", "parked"), data
    assert detail(data, "test").endswith("timeout after 1s, twice; " + lifts), data["evidence"]
    code, shown, _ = run_cli(project, "run", "show", "t1")
    assert code == 0 and "timeout after 1s" in shown["question"] and lifts in shown["question"], shown["question"]
    assert lifts in data["brief"], data["brief"]


MODULE = '{"name": "shop", "type": "module", "scripts": {"test": "node --test"}}\n'
TOTAL_MJS = "export const total = (items) => items.reduce((a, b) => a + b, 0)\n"
TEST_TOTAL_MJS = 'import test from "node:test"\nimport assert from "node:assert"\nimport { total } from "./price.js"\n\ntest("total", () => assert.strictEqual(total([1, 2]), 3))\n'
TEST_MEAN_MJS = 'import test from "node:test"\nimport assert from "node:assert"\nimport { mean } from "./price.js"\n\n%s("mean", () => assert.strictEqual(mean([1, 3]), 2))\n'


@NODE
@pytest.mark.parametrize(("mean", "call", "verdict"), [("0", "test.skip", "fail"), ("items.reduce((a, b) => a + b, 0) / items.length", "test", "pass")])
def test_a_whole_suite_earns_the_pass_only_when_more_tests_pass_than_before(project: Path, mean: str, call: str, verdict: str):
    """npm test cannot be aimed at one file. With the new test skipped the other tests pass on both sides, and the run is
    red before only because the new file does not load: nothing went from failing to passing."""
    begun(project, {"package.json": MODULE, "price.js": TOTAL_MJS, "total.test.js": TEST_TOTAL_MJS})
    write(project, {"price.js": TOTAL_MJS + f"export const mean = (items) => {mean}\n", "mean.test.js": TEST_MEAN_MJS % call})
    data = verified(project)
    assert data["verdict"] == verdict, data["evidence"]
    assert ("no more tests pass on the change than on the base (1 and 1)" in detail(data)) == (verdict == "fail"), detail(data)


SKIPPED_CASE = ("import unittest\n\nfrom price import mean\n\n\nclass T(unittest.TestCase):\n    %sdef test_mean(self):\n"
                "        self.assertEqual(mean([1, 3]), 2)\n")
TOTAL_CASE = "import unittest\n\nfrom price import total\n\n\nclass T(unittest.TestCase):\n    def test_total(self):\n        self.assertEqual(total([1, 2]), 3)\n"


@pytest.mark.parametrize(("mean", "mark", "verdict"), [(WRONG, '@unittest.skip("later")\n    ', "fail"), (RIGHT, "", "pass")])
def test_a_skipped_unittest_case_earns_no_pass(project: Path, mean: str, mark: str, verdict: str):
    begun(project, {"price.py": PRICE, "test_total.py": TOTAL_CASE})
    write(project, {"price.py": PRICE + MEAN % mean, "test_mean.py": SKIPPED_CASE % mark})
    data = verified(project)
    assert data["verdict"] == verdict, data["evidence"]


def test_a_frozen_command_can_pass_with_the_requested_calculation_unchecked(project: Path, tmp_path: Path):
    opened(project, PYTEST, {**INI, "price.py": PRICE, "tests/test_price.py": TEST_TOTAL})
    frozen(project, 'def test_zero():\n    assert mean([0]) == 0\n\n\n@pytest.mark.skip(reason="private reason")\n')
    write(project, {"price.py": PRICE + MEAN % WRONG})
    git(tmp_path, "init", "-q", "--bare", str(tmp_path / "origin.git"))
    git(project, "remote", "add", "origin", str(tmp_path / "origin.git"))
    data = verified(project)
    row, = [item for item in data["evidence"] if item["check"] == EXAMPLE]
    assert data["verdict"] == row["result"] == "pass"
    assert row["skipped"] == 1 and "base_skipped" not in row
    warning = "frozen examples skipped 1 test on the change"
    assert warning in data["brief"].lower()
    code, status, _ = run_cli(project, "status", "--work", "--ticket", "t1", "--session", "s")
    assert code == 0 and status["runs"][0]["last_verdict"]["example_skips"] == 1
    assert warning in status["action"].lower()
    code, event, _ = run_cli(project, "run", "show", "t1", "--check", EXAMPLE)
    assert code == 0 and event["events"][-1]["results"][0]["skipped"] == 1
    code, sealed, _ = run_cli(project, "seal", "t1", "--session", "s")
    assert code == 0, sealed
    for text in (sealed["report"]["summary"], sealed["report"]["say"], sealed["report"]["body"]):
        assert text.lower().count(warning) == 1
        assert "a test fails without the change" not in text
        assert "private reason" not in text and EXAMPLE not in text
