"""One reader says how many tests a run passed, failed and skipped, by the summary the runner printed itself."""

from __future__ import annotations

import pytest

from factory_cli import tally
from factory_cli.tally import Tally

NODE = "\N{INFORMATION SOURCE} tests 4\n\N{INFORMATION SOURCE} suites 0\n\N{INFORMATION SOURCE} pass 1\n\N{INFORMATION SOURCE} fail 1\n" \
       "\N{INFORMATION SOURCE} cancelled 0\n\N{INFORMATION SOURCE} skipped 1\n\N{INFORMATION SOURCE} todo 1\n\N{INFORMATION SOURCE} duration_ms 50.1\n"
GO_V = "=== RUN   TestA\n--- PASS: TestA (0.00s)\n=== RUN   TestB\n    --- PASS: TestB/sub (0.00s)\n--- SKIP: TestB (0.00s)\nPASS\nok  \tshop/a\t0.2s\n"


@pytest.mark.parametrize(("output", "found"), [
    ("..s [100%]\n2 passed, 1 skipped in 0.01s\n", Tally(2, 0, 1)),
    ("===== 1 failed, 2 passed, 1 xfailed, 1 xpassed, 3 warnings in 1.20s =====\n", Tally(2, 1, 2)),
    ("\x1b[32m===== \x1b[1m3 passed\x1b[0m\x1b[32m in 0.10s =====\x1b[0m\n", Tally(3, 0, 0)),
    ("!!! Interrupted: 1 error during collection !!!\n===== 1 error in 0.05s =====\n", Tally(0, 0, 0, 1)),
    ("no tests ran in 0.00s\n", Tally(0, 0, 0)),
    ("4 deselected in 0.00s\n", Tally(0, 0, 0)),
    ("Ran 5 tests in 0.001s\n\nFAILED (failures=1, errors=1, skipped=1, expected failures=1)\n", Tally(1, 2, 2)),
    ("Ran 2 tests in 0.001s\n\nOK (skipped=2)\n", Tally(0, 0, 2)),
    ("Ran 0 tests in 0.000s\n\nNO TESTS RAN\n", Tally(0, 0, 0)),
    ("Ran 0 tests in 0.000s\n\nOK (skipped=1)\n", Tally(0, 0, 1)),
    ("Ran 0 tests in 0.000s\n\nOK (skipped=1)\nRan 1 test in 0.001s\n\nOK\n", Tally(1, 0, 1)),
    (NODE, Tally(1, 1, 2)),
    (NODE.replace("\N{INFORMATION SOURCE}", "#"), Tally(1, 1, 2)),
    ("Test Suites: 1 failed, 1 passed, 2 total\nTests:       1 skipped, 2 passed, 3 total\n", Tally(2, 0, 1, 1)),
    ("Tests:       1 failed, 1 todo, 2 passed, 4 total\nTest Suites: 1 failed, 1 total\n", Tally(2, 1, 1)),
    (" Test Files  1 failed | 1 passed (2)\n      Tests  1 failed | 2 passed | 1 skipped (4)\n", Tally(2, 1, 1)),
    ("No tests found, exiting with code 1\n", Tally(0, 0, 0)),
    ("  2 passing (5ms)\n  1 pending\n  1 failing\n", Tally(2, 1, 1)),
    ("test result: ok. 2 passed; 0 failed; 1 ignored; 0 measured; 3 filtered out; finished in 0.00s\n", Tally(2, 0, 1)),
    (GO_V, Tally(1, 0, 1)),
    ("ok  \tshop/a\t0.2s\nFAIL\tshop/b\t0.1s\nFAIL\tshop/c [build failed]\n?   \tshop/d\t[no test files]\n", Tally(1, 1, 0, 1)),
    ("ok  \tshop/a\t0.2s [no tests to run]\n", Tally(0, 0, 0)),
    ("2 passed in 0.01s\n" + NODE, Tally(3, 1, 2)),  # a command that runs two runners: added up
])
def test_a_summary_is_read_as_the_runner_prints_it(output: str, found: Tally):
    assert tally.read(output) == found


@pytest.mark.parametrize("output", ["", "Error: no test specified\n", "5 requests in 0.3s\n", "all 3 tests passed\n", "exit 1\n",
                                    "Tests are fun (really)\n", "ok\n"])
def test_output_that_is_no_summary_says_nothing(output: str):
    """Then the exit code is all there is: a guess here would take a pass from a script that tests in its own way."""
    assert tally.read(output) is None


def run(code: int, output: str) -> dict:
    return {"code": code, "output": output}


@pytest.mark.parametrize(("base", "head", "why"), [
    (run(2, "1 error in 0.05s"), run(0, "1 skipped in 0.00s"), "no test passed on the change (1 skipped)"),
    (run(2, "1 error in 0.05s"), run(0, "1 xfailed in 0.00s"), "no test passed on the change (1 skipped)"),
    (run(1, "Error: no test specified"), run(0, NODE.replace("pass 1", "pass 0")), "no test passed on the change (1 failed, 2 skipped)"),
    (run(1, "2 passed in 0.1s\nFAIL Required test coverage of 90% not reached"), run(0, "3 passed in 0.1s"),
     "no test failed on the base, which is red for another reason (exit 1; 2 passed)"),
    (run(1, "1 failed, 3 passed in 0.1s"), run(0, "3 passed, 1 skipped in 0.1s"),
     "no more tests pass on the change than on the base (3 and 3)"),
])
def test_a_green_run_in_which_no_test_went_from_failing_to_passing_earns_nothing(base: dict, head: dict, why: str):
    assert tally.unearned(base, head, same_tests=True) == why


def test_a_reproduction_whose_fix_takes_an_old_test_out_keeps_its_pass():
    """Its two sides are two commits with tests of their own: a test that held the fault to be right goes with the fix, and
    then no more tests pass than before."""
    before, after = run(1, "1 failed, 3 passed in 0.1s"), run(0, "3 passed in 0.1s")
    assert tally.unearned(before, after) is None and tally.unearned(before, after, same_tests=True)


@pytest.mark.parametrize(("base", "head"), [
    (run(2, "1 error in 0.05s"), run(0, "1 passed in 0.00s")),
    (run(1, "1 failed, 3 passed in 0.1s"), run(0, "4 passed in 0.1s")),
    (run(2, "1 error in 0.05s"), run(0, "1 passed, 1 skipped in 0.00s")),
    (run(1, ""), run(0, "")),  # a script that tests in its own way
    (run(1, "ImportError while loading conftest"), run(0, "2 passed in 0.1s")),  # the base could not start for want of the change
])
def test_a_test_that_fails_before_and_passes_now_earns_the_pass(base: dict, head: dict):
    assert tally.unearned(base, head, same_tests=True) is None
