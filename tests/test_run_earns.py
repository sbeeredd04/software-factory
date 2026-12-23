"""What a test run earns: a pass only when a test of the change failed before and passed with it, each changed test file
answered for itself, and a base side on which the tests could run at all."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from conftest import run_cli
from test_change_runner import INI, PYTEST, begun, change_tests
from test_overturned import write
from test_test_files import opened, verified

NODE = pytest.mark.skipif(shutil.which("node") is None or shutil.which("npm") is None, reason="node and npm are not installed")
PRICE = "def total(items):\n    return sum(items)\n"
TEST_TOTAL = "from price import total\n\n\ndef test_total():\n    assert total([1, 2]) == 3\n"
MEAN = "\n\ndef mean(items):\n    return %s\n"
TEST_MEAN = "import pytest\nfrom price import mean\n\n\n%sdef test_mean():\n    assert mean([1, 3]) == 2\n"
RIGHT, WRONG = "sum(items) / len(items)", "0"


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
    example = ".factory/tickets/t1/examples/accept-mean.py"
    for name, text in ((example, f"# run: python3 -m pytest -q {example}\n" + TEST_MEAN % "@pytest.mark.skip\n"),
                       (".factory/tickets/t1/examples/NO_REJECT.md", "it refuses nothing\n")):
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        (project / name).write_text(text)
    code, data, _ = run_cli(project, "freeze", "t1")
    assert code == 0, data
    write(project, {"price.py": PRICE + MEAN % WRONG})
    data = verified(project)
    assert data["verdict"] == "fail" and "no test passed on the change (1 skipped); does not discriminate" in detail(data, example), data["evidence"]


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
