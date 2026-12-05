"""Failing units: what pytest and go test print, read back, and the narrow command built from it.

The outputs below were captured from pytest 9.2 and Go 1.22 (golang:1.22-alpine).
"""

from __future__ import annotations

import shlex
from pathlib import Path

from factory_cli import failing_units as fu

PY_SUITE = ".F.FFE                                                                   [100%]\n==================================== ERRORS ====================================\n__________________________ ERROR at setup of test_err __________________________\n\n    @pytest.fixture\n    def broken():\n>       raise RuntimeError(\"fixture boom\")\nE       RuntimeError: fixture boom\n\ntests/test_a.py:15: RuntimeError\n=================================== FAILURES ===================================\n___________________________________ test_bad ___________________________________\n\n    def test_bad():\n>       assert 1 == 2\nE       assert 1 == 2\n\ntests/test_a.py:7: AssertionError\n_______________________________ test_param[x$y] ________________________________\n\nv = 'x$y'\n\n    @pytest.mark.parametrize(\"v\", [\"a b\", \"x$y\", \"[z]\"])\n    def test_param(v):\n>       assert v == \"a b\"\nE       AssertionError: assert 'x$y' == 'a b'\nE         \nE         - a b\nE         + x$y\n\ntests/test_a.py:11: AssertionError\n_______________________________ test_param[[z]] ________________________________\n\nv = '[z]'\n\n    @pytest.mark.parametrize(\"v\", [\"a b\", \"x$y\", \"[z]\"])\n    def test_param(v):\n>       assert v == \"a b\"\nE       AssertionError: assert '[z]' == 'a b'\nE         \nE         - a b\nE         + [z]\n\ntests/test_a.py:11: AssertionError\n=========================== short test summary info ============================\nFAILED tests/test_a.py::test_bad - assert 1 == 2\nFAILED tests/test_a.py::test_param[x$y] - AssertionError: assert 'x$y' == 'a b'\nFAILED tests/test_a.py::test_param[[z]] - AssertionError: assert '[z]' == 'a b'\nERROR tests/test_a.py::test_err - RuntimeError: fixture boom\n3 failed, 2 passed, 1 error in 0.02s"
PY_COLLECT = "\n==================================== ERRORS ====================================\n_____________________ ERROR collecting tests/test_coll.py ______________________\nImportError while importing test module '/x/proj/tests/test_coll.py'.\nHint: make sure your test modules/packages have valid Python names.\nTraceback:\n/usr/lib/python3.12/importlib/__init__.py:90: in import_module\n    return _bootstrap._gcd_import(name[level:], package, level)\n           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\ntests/test_coll.py:1: in <module>\n    import nonexistent_module_xyz\nE   ModuleNotFoundError: No module named 'nonexistent_module_xyz'\n=========================== short test summary info ============================\nERROR tests/test_coll.py\n!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!\n1 error in 0.04s"
PY_RA = ".FE.F                                                                    [100%]\n==================================== ERRORS ====================================\n__________________________ ERROR at setup of test_err __________________________\n\n    @pytest.fixture\n    def broken():\n>       raise RuntimeError(\"fixture boom\")\nE       RuntimeError: fixture boom\n\ntests/test_a.py:15: RuntimeError\n=================================== FAILURES ===================================\n___________________________________ test_bad ___________________________________\n\n    def test_bad():\n>       assert 1 == 2\nE       assert 1 == 2\n\ntests/test_a.py:7: AssertionError\n_______________________________ test_param[x$y] ________________________________\n\nv = 'x$y'\n\n    @pytest.mark.parametrize(\"v\", [\"a b\", \"x$y\", \"[z]\"])\n    def test_param(v):\n>       assert v == \"a b\"\nE       AssertionError: assert 'x$y' == 'a b'\nE         \nE         - a b\nE         + x$y\n\ntests/test_a.py:11: AssertionError\n==================================== PASSES ====================================\n=========================== short test summary info ============================\nPASSED tests/test_a.py::test_ok\nPASSED tests/test_a.py::test_param[a b]\nERROR tests/test_a.py::test_err - RuntimeError: fixture boom\nFAILED tests/test_a.py::test_bad - assert 1 == 2\nFAILED tests/test_a.py::test_param[x$y] - AssertionError: assert 'x$y' == 'a b'\n2 failed, 2 passed, 1 error in 0.01s"
PY_MISSING = "ERROR: not found: /x/proj/tests/test_a.py::test_missing\n(no match in any of [<Module test_a.py>])\n\n\nno tests ran in 0.00s"
PY_RA_COLLECT = "\n==================================== ERRORS ====================================\n_____________________ ERROR collecting tests/test_coll.py ______________________\nImportError while importing test module '/x/proj/tests/test_coll.py'.\nHint: make sure your test modules/packages have valid Python names.\nTraceback:\n/usr/lib/python3.12/importlib/__init__.py:90: in import_module\n    return _bootstrap._gcd_import(name[level:], package, level)\n           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\ntests/test_coll.py:1: in <module>\n    import nonexistent_module_xyz\nE   ModuleNotFoundError: No module named 'nonexistent_module_xyz'\n=========================== short test summary info ============================\nERROR tests/test_coll.py\n!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!\n1 error in 0.04s"

GO_SUITE = "--- FAIL: TestBad (0.00s)\n    --- FAIL: TestBad/sub_case (0.00s)\n        a_test.go:4: boom\nFAIL\nFAIL\texample.com/m/a\t0.001s\nok  \texample.com/m/b\t0.004s\nFAIL\n"
GO_BUILD_FAILED = "# example.com/m/b [example.com/m/b.test]\nb/b.go:2:14: syntax error: unexpected {, expected )\nFAIL\texample.com/m/b [build failed]\n--- FAIL: TestBad (0.00s)\n    --- FAIL: TestBad/sub_case (0.00s)\n        a_test.go:4: boom\nFAIL\nFAIL\texample.com/m/a\t0.001s\nFAIL\n"
GO_PANIC = "--- FAIL: TestBad (0.00s)\n    --- FAIL: TestBad/sub_case (0.00s)\n        a_test.go:5: boom\n--- FAIL: TestPanic (0.00s)\npanic: assignment to entry in nil map [recovered]\n\tpanic: assignment to entry in nil map\n\ngoroutine 10 [running]:\ntesting.tRunner.func1.2({0x125600, 0x178f90})\n\t/usr/local/go/src/testing/testing.go:1631 +0x1c4\ntesting.tRunner.func1()\n\t/usr/local/go/src/testing/testing.go:1634 +0x33c\npanic({0x125600?, 0x178f90?})\n\t/usr/local/go/src/runtime/panic.go:770 +0x124\nexample.com/m/a.TestPanic(0x400012ab60?)\n\t/m/a/p_test.go:3 +0x34\ntesting.tRunner(0x400012ab60, 0x152330)\n\t/usr/local/go/src/testing/testing.go:1689 +0xec\ncreated by testing.(*T).Run in goroutine 1\n\t/usr/local/go/src/testing/testing.go:1742 +0x318\nFAIL\texample.com/m/a\t0.005s\nFAIL\n"
GO_V_TWO = "=== RUN   TestOK\n--- PASS: TestOK (0.00s)\n=== RUN   TestSkip\n    a_test.go:4: later\n--- SKIP: TestSkip (0.00s)\n=== RUN   TestBad\n=== RUN   TestBad/sub_case\n    a_test.go:5: boom\n--- FAIL: TestBad (0.00s)\n    --- FAIL: TestBad/sub_case (0.00s)\nFAIL\nFAIL\texample.com/m/a\t0.001s\n=== RUN   TestB\n--- PASS: TestB (0.00s)\nPASS\nok  \texample.com/m/b\t0.001s\nFAIL\n"
GO_V_BUILD_FAILED = "# example.com/m/b [example.com/m/b.test]\nb/b.go:2:14: syntax error: unexpected {, expected )\nFAIL\texample.com/m/b [build failed]\n=== RUN   TestOK\n--- PASS: TestOK (0.00s)\nPASS\nok  \texample.com/m/a\t0.001s\nFAIL\n"
GO_V_NOTHING = "testing: warning: no tests to run\nPASS\nok  \texample.com/m/a\t0.001s [no tests to run]\ntesting: warning: no tests to run\nPASS\nok  \texample.com/m/b\t0.001s [no tests to run]\n"


def test_runner_reads_pytest_and_go_test_run_directly():
    commands = ["python3 -m pytest -q", "go test ./...", "npm test", "cd sub && pytest", "pytest $ARGS"]
    assert [fu.runner(cmd) for cmd in commands] == ["pytest", "go", None, None, None]


def test_pytest_failing_units_are_the_summary_node_ids_in_order():
    assert fu.failing("pytest", PY_SUITE) == [
        "tests/test_a.py::test_bad", "tests/test_a.py::test_param[x$y]",
        "tests/test_a.py::test_param[[z]]", "tests/test_a.py::test_err",
    ]


def test_pytest_collection_error_names_the_file():
    assert fu.failing("pytest", PY_COLLECT) == ["tests/test_coll.py"]


def test_pytest_states_read_pass_fail_and_setup_error():
    units = ["tests/test_a.py::test_ok", "tests/test_a.py::test_bad", "tests/test_a.py::test_err",
             "tests/test_a.py::test_param[a b]", "tests/test_a.py::test_param[x$y]", "tests/test_a.py::test_gone"]
    assert fu.states("pytest", PY_RA, units) == dict(zip(units, ["clear", "red", "red", "clear", "red", "unknown"]))


def test_pytest_unknown_node_id_is_absent_and_the_rest_unknown():
    units = ["tests/test_a.py::test_missing", "tests/test_a.py::test_ok"]
    assert fu.states("pytest", PY_MISSING, units) == {units[0]: "absent", units[1]: "unknown"}


def test_pytest_collection_error_makes_the_file_red_and_stops_the_rest():
    units = ["tests/test_coll.py", "tests/test_coll.py::test_never", "tests/test_a.py::test_ok"]
    assert fu.states("pytest", PY_RA_COLLECT, units) == dict(zip(units, ["red", "red", "unknown"]))


def test_pytest_plan_quotes_node_ids_and_splits_out_absent_files(tmp_path: Path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("")
    units = ["tests/test_a.py::test_param[x$y]", "tests/test_a.py::test_param[a b]", "tests/test_new.py::test_x"]
    plan = fu.targeted("pytest", "python3 -m pytest -q", units, tmp_path)
    assert (shlex.split(plan.command)[4:], plan.units, plan.absent) == (["-rA", *units[:2]], units[:2], units[2:])


def test_pytest_plan_refuses_a_command_aimed_at_a_path(tmp_path: Path):
    (tmp_path / "tests").mkdir()
    assert fu.targeted("pytest", "pytest -q tests", ["tests/test_a.py::t"], tmp_path) is None


def test_pytest_plan_refuses_a_node_id_outside_the_tree(tmp_path: Path):
    assert fu.targeted("pytest", "pytest -q", ["../x/test_a.py::t"], tmp_path) is None


def test_go_failing_units_are_package_and_top_level_test():
    assert fu.failing("go", GO_SUITE) == ["example.com/m/a::TestBad"]


def test_go_build_failure_is_a_bare_package_unit():
    assert fu.failing("go", GO_BUILD_FAILED) == ["example.com/m/b", "example.com/m/a::TestBad"]


def test_go_panic_keeps_the_tests_that_printed_fail():
    assert fu.failing("go", GO_PANIC) == ["example.com/m/a::TestBad", "example.com/m/a::TestPanic"]


def test_go_package_failing_without_a_test_name_cannot_be_narrowed():
    assert fu.failing("go", "panic: in init\nFAIL\texample.com/m/a\t0.005s\nFAIL\n") is None


def test_go_states_need_a_pass_line_and_a_passing_package_for_absent():
    units = ["example.com/m/a::TestOK", "example.com/m/a::TestBad", "example.com/m/a::TestSkip",
             "example.com/m/b::TestB", "example.com/m/b::TestGone", "example.com/m/a::TestGone",
             "example.com/m/c::TestX"]
    assert fu.states("go", GO_V_TWO, units) == dict(zip(
        units, ["clear", "red", "unknown", "clear", "absent", "unknown", "unknown"]))


def test_go_run_matching_nothing_is_absent_never_clear():
    assert fu.states("go", GO_V_NOTHING, ["example.com/m/a::TestNope"]) == {"example.com/m/a::TestNope": "absent"}


def test_go_states_after_a_build_failure():
    units = ["example.com/m/b::TestB", "example.com/m/b", "example.com/m/a::TestOK", "example.com/m/a"]
    assert fu.states("go", GO_V_BUILD_FAILED, units) == dict(zip(units, ["red", "red", "clear", "clear"]))


def _module(tmp_path: Path) -> Path:
    (tmp_path / "go.mod").write_text("module example.com/m\n\ngo 1.22\n")
    for name in ("a", "b"):
        (tmp_path / name).mkdir()
        (tmp_path / name / f"{name}.go").write_text(f"package {name}\n")
    return tmp_path


def test_go_plan_runs_only_the_failing_packages_and_tests(tmp_path: Path):
    units = ["example.com/m/a::TestBad", "example.com/m/b", "example.com/m/c::TestX"]
    plan = fu.targeted("go", "go test ./...", units, _module(tmp_path))
    assert (plan.command, plan.units, plan.absent) == (
        "go test -count=1 -v -run '^(TestBad)$' ./a ./b", units[:2], units[2:])


def test_go_plan_keeps_the_configured_flags(tmp_path: Path):
    plan = fu.targeted("go", "go test -race -tags integration ./...", ["example.com/m/a::TestBad"], _module(tmp_path))
    assert plan.command == "go test -race -tags integration -count=1 -v -run '^(TestBad)$' ./a"


def test_go_plan_with_only_build_failures_runs_no_test(tmp_path: Path):
    plan = fu.targeted("go", "go test ./...", ["example.com/m/b"], _module(tmp_path))
    assert plan.command == "go test -count=1 -v -run '^$' ./b"


def test_go_plan_refuses_a_package_outside_the_module(tmp_path: Path):
    assert fu.targeted("go", "go test ./...", ["other.org/x::TestA"], _module(tmp_path)) is None
