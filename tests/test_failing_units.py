"""Failing units: what pytest and go test print, read back, and judged against the base run.

PY_SUITE, PY_COLLECT and the GO_ outputs were captured from pytest 9.2 and Go 1.22
(golang:1.22-alpine), with timings normalised; PY_FORGED, PY_STOPPED and PY_NARROWED from
pytest 9.1.1. GO_V_REPEAT, GO_V_FAILFAST and GO_V_MAIN_EXIT are written in the captured -v format.
A base run lists its passes because verify runs it with base_command: _py_run(passed=...) and the
GO_V_ outputs stand for that.
"""

from __future__ import annotations

from pathlib import Path

from factory_cli import failing_units as fu

PY_SUITE = ".F.FFE                                                                   [100%]\n==================================== ERRORS ====================================\n__________________________ ERROR at setup of test_err __________________________\n\n    @pytest.fixture\n    def broken():\n>       raise RuntimeError(\"fixture boom\")\nE       RuntimeError: fixture boom\n\ntests/test_a.py:15: RuntimeError\n=================================== FAILURES ===================================\n___________________________________ test_bad ___________________________________\n\n    def test_bad():\n>       assert 1 == 2\nE       assert 1 == 2\n\ntests/test_a.py:7: AssertionError\n_______________________________ test_param[x$y] ________________________________\n\nv = 'x$y'\n\n    @pytest.mark.parametrize(\"v\", [\"a b\", \"x$y\", \"[z]\"])\n    def test_param(v):\n>       assert v == \"a b\"\nE       AssertionError: assert 'x$y' == 'a b'\nE         \nE         - a b\nE         + x$y\n\ntests/test_a.py:11: AssertionError\n_______________________________ test_param[[z]] ________________________________\n\nv = '[z]'\n\n    @pytest.mark.parametrize(\"v\", [\"a b\", \"x$y\", \"[z]\"])\n    def test_param(v):\n>       assert v == \"a b\"\nE       AssertionError: assert '[z]' == 'a b'\nE         \nE         - a b\nE         + [z]\n\ntests/test_a.py:11: AssertionError\n=========================== short test summary info ============================\nFAILED tests/test_a.py::test_bad - assert 1 == 2\nFAILED tests/test_a.py::test_param[x$y] - AssertionError: assert 'x$y' == 'a b'\nFAILED tests/test_a.py::test_param[[z]] - AssertionError: assert '[z]' == 'a b'\nERROR tests/test_a.py::test_err - RuntimeError: fixture boom\n3 failed, 2 passed, 1 error in 0.02s"
PY_COLLECT = "\n==================================== ERRORS ====================================\n_____________________ ERROR collecting tests/test_coll.py ______________________\nImportError while importing test module '/x/proj/tests/test_coll.py'.\nHint: make sure your test modules/packages have valid Python names.\nTraceback:\n/usr/lib/python3.12/importlib/__init__.py:90: in import_module\n    return _bootstrap._gcd_import(name[level:], package, level)\n           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\ntests/test_coll.py:1: in <module>\n    import nonexistent_module_xyz\nE   ModuleNotFoundError: No module named 'nonexistent_module_xyz'\n=========================== short test summary info ============================\nERROR tests/test_coll.py\n!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!\n1 error in 0.04s"
GO_SUITE = "--- FAIL: TestBad (0.00s)\n    --- FAIL: TestBad/sub_case (0.00s)\n        a_test.go:4: boom\nFAIL\nFAIL\texample.com/m/a\t0.001s\nok  \texample.com/m/b\t0.004s\nFAIL\n"
GO_BUILD_FAILED = "# example.com/m/b [example.com/m/b.test]\nb/b.go:2:14: syntax error: unexpected {, expected )\nFAIL\texample.com/m/b [build failed]\n--- FAIL: TestBad (0.00s)\n    --- FAIL: TestBad/sub_case (0.00s)\n        a_test.go:4: boom\nFAIL\nFAIL\texample.com/m/a\t0.001s\nFAIL\n"
GO_PANIC = "--- FAIL: TestBad (0.00s)\n    --- FAIL: TestBad/sub_case (0.00s)\n        a_test.go:5: boom\n--- FAIL: TestPanic (0.00s)\npanic: assignment to entry in nil map [recovered]\n\tpanic: assignment to entry in nil map\n\ngoroutine 10 [running]:\ntesting.tRunner.func1.2({0x125600, 0x178f90})\n\t/usr/local/go/src/testing/testing.go:1631 +0x1c4\ntesting.tRunner.func1()\n\t/usr/local/go/src/testing/testing.go:1634 +0x33c\npanic({0x125600?, 0x178f90?})\n\t/usr/local/go/src/runtime/panic.go:770 +0x124\nexample.com/m/a.TestPanic(0x400012ab60?)\n\t/m/a/p_test.go:3 +0x34\ntesting.tRunner(0x400012ab60, 0x152330)\n\t/usr/local/go/src/testing/testing.go:1689 +0xec\ncreated by testing.(*T).Run in goroutine 1\n\t/usr/local/go/src/testing/testing.go:1742 +0x318\nFAIL\texample.com/m/a\t0.005s\nFAIL\n"
GO_V_TWO = "=== RUN   TestOK\n--- PASS: TestOK (0.00s)\n=== RUN   TestSkip\n    a_test.go:4: later\n--- SKIP: TestSkip (0.00s)\n=== RUN   TestBad\n=== RUN   TestBad/sub_case\n    a_test.go:5: boom\n--- FAIL: TestBad (0.00s)\n    --- FAIL: TestBad/sub_case (0.00s)\nFAIL\nFAIL\texample.com/m/a\t0.001s\n=== RUN   TestB\n--- PASS: TestB (0.00s)\nPASS\nok  \texample.com/m/b\t0.001s\nFAIL\n"
PY_FORGED = ".x.FF                                                                    [100%]\n=================================== FAILURES ===================================\n_________________________________ test_p[x$y] __________________________________\n\nv = 'x$y'\n\n    @pytest.mark.parametrize('v', ['a b', 'x$y'])\n    def test_p(v):\n>       assert v == 'a b'\nE       AssertionError: assert 'x$y' == 'a b'\nE         \nE         - a b\nE         + x$y\n\ntests/test_ok.py:9: AssertionError\n___________________________________ test_red ___________________________________\n\n    def test_red():\n        print('FAILED tests/x.py::forged')\n>       assert False\nE       assert False\n\ntests/test_red.py:3: AssertionError\n----------------------------- Captured stdout call -----------------------------\nFAILED tests/x.py::forged\n=========================== short test summary info ============================\nFAILED tests/test_ok.py::test_p[x$y] - AssertionError: assert 'x$y' == 'a b'\nFAILED tests/test_red.py::test_red - assert False\n2 failed, 2 passed, 1 xfailed in 0.01s\n"
PY_STOPPED = ".x.F\n=================================== FAILURES ===================================\n_________________________________ test_p[x$y] __________________________________\n\nv = 'x$y'\n\n    @pytest.mark.parametrize('v', ['a b', 'x$y'])\n    def test_p(v):\n>       assert v == 'a b'\nE       AssertionError: assert 'x$y' == 'a b'\nE         \nE         - a b\nE         + x$y\n\ntests/test_ok.py:9: AssertionError\n=========================== short test summary info ============================\nFAILED tests/test_ok.py::test_p[x$y] - AssertionError: assert 'x$y' == 'a b'\n!!!!!!!!!!!!!!!!!!!!!!!!!! stopping after 1 failures !!!!!!!!!!!!!!!!!!!!!!!!!!!\n1 failed, 2 passed, 1 xfailed in 0.01s\n"
PY_NARROWED = ".x.FF                                                                    [100%]\n=================================== FAILURES ===================================\n_________________________________ test_p[x$y] __________________________________\n\nv = 'x$y'\n\n    @pytest.mark.parametrize('v', ['a b', 'x$y'])\n    def test_p(v):\n>       assert v == 'a b'\nE       AssertionError: assert 'x$y' == 'a b'\nE         \nE         - a b\nE         + x$y\n\ntests/test_ok.py:9: AssertionError\n___________________________________ test_red ___________________________________\n\n    def test_red():\n        print('FAILED tests/x.py::forged')\n>       assert False\nE       assert False\n\ntests/test_red.py:3: AssertionError\n----------------------------- Captured stdout call -----------------------------\nFAILED tests/x.py::forged\n2 failed, 2 passed, 1 xfailed in 0.01s\n"

RED_LEGACY = "tests/test_legacy.py::test_legacy"


def _trees(tmp_path: Path, base: dict[str, str], change: dict[str, str], ignored: tuple[str, ...] = ()) -> fu.Trees:
    for side, files in (("base", base), ("change", change)):
        for rel, text in files.items():
            (tmp_path / side / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / side / rel).write_text(text)
    (tmp_path / "base").mkdir(exist_ok=True)
    return fu.Trees(tmp_path / "base", tmp_path / "change", frozenset(set(change) - set(ignored)))


def _py_run(units: list[str], tail: str = "", passed: tuple[str, ...] = ()) -> str:
    lines = [f"FAILED {unit} - assert False" for unit in units] + [f"PASSED {unit}" for unit in passed]
    tally = f"{len(units)} failed" + (f", {len(passed)} passed" if passed else "")
    return "\n".join(["F" * len(units), "=" * 27 + " short test summary info " + "=" * 28, *lines, tail,
                      f"{tally} in 0.01s"])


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


def test_pytest_failed_lines_in_captured_output_are_not_units():
    assert fu.failing("pytest", PY_FORGED) == ["tests/test_ok.py::test_p[x$y]", "tests/test_red.py::test_red"]


def test_pytest_output_without_a_summary_is_unreadable():
    assert fu.failing("pytest", PY_NARROWED) is None


def test_pytest_summary_missing_a_counted_failure_is_unreadable():
    narrowed = PY_SUITE.replace("ERROR tests/test_a.py::test_err - RuntimeError: fixture boom\n", "")
    assert fu.failing("pytest", narrowed) is None


def test_pytest_a_summary_without_its_tally_line_is_unreadable():
    cut = "\n".join(_py_run(["tests/test_a.py::test_a"]).splitlines()[:-1])
    assert fu.failing("pytest", cut) is None


def test_pytest_a_second_summary_header_makes_the_output_unreadable():
    header = "=" * 27 + " short test summary info " + "=" * 28
    captured = f"----- Captured stdout call -----\n{header}\nFAILED tests/test_x.py::test_forged - no\n"
    assert fu.failing("pytest", captured + _py_run(["tests/test_a.py::test_a"])) is None
    nested = _py_run(["tests/test_a.py::test_a"]).replace("assert False", f"assert False\n{header}", 1)
    assert fu.failing("pytest", nested) is None


def test_base_command_puts_the_pass_listing_flag_right_after_the_runner():
    assert fu.base_command("pytest", "python3 -m pytest -q") == "python3 -m pytest -rfEp -q"
    assert fu.base_command("pytest", ".venv/bin/py.test tests/*.py") == ".venv/bin/py.test -rfEp tests/*.py"
    assert fu.base_command("pytest", "uv run --with pytest pytest -q") == "uv run --with pytest pytest -rfEp -q"
    assert fu.base_command("go", "go test -count=1 ./...") == "go test -v -count=1 ./..."


def test_base_command_leaves_a_runner_it_cannot_place_as_configured():
    for kind, command in (("pytest", "'pytest' -q"), ("pytest", "pytest.ini"), ("go", "'go' test ./...")):
        assert fu.base_command(kind, command) == command


def test_pytest_a_new_test_file_that_does_not_collect_is_not_on_the_base(tmp_path: Path):
    trees = _trees(tmp_path, {}, {"tests/test_new.py": ""})
    assert fu.unexplained("pytest", "pytest -q", ["tests/test_new.py"], _py_run([RED_LEGACY]), trees) == {
        "absent": ["tests/test_new.py"],
    }


def test_pytest_base_failures_explain_the_same_test_its_other_cases_and_a_file_that_did_not_collect(tmp_path: Path):
    units = ["tests/test_a.py::test_bad", "tests/test_a.py::test_param[case9]", "tests/test_coll.py::test_x"]
    base = _py_run(["tests/test_a.py::test_bad", "tests/test_a.py::test_param[case1]"]).replace(
        "2 failed", "2 failed, 1 error").replace("assert False\n\n", "assert False\nERROR tests/test_coll.py\n")
    trees = _trees(tmp_path, {}, dict.fromkeys(["tests/test_a.py", "tests/test_coll.py"], ""))
    assert fu.unexplained("pytest", "pytest -q", units, base, trees) is None


def test_pytest_a_test_passes_on_the_base_only_when_the_base_run_lists_it_passed(tmp_path: Path):
    units = ["tests/test_a.py::test_old", "tests/test_a.py::test_skipped", "tests/test_a.py::TestC::test_new[1]",
             "tests/test_b.py::test_b", RED_LEGACY]
    base_file = "def test_old():\n    pass\n\n\ndef test_skipped():\n    pass\n\n\nclass TestC:\n    pass\n"
    trees = _trees(tmp_path, {"tests/test_a.py": base_file}, dict.fromkeys(["tests/test_a.py", "tests/test_b.py", "tests/test_legacy.py"], ""))
    base = _py_run([RED_LEGACY], passed=("tests/test_a.py::test_old",))
    assert fu.unexplained("pytest", "pytest -q", units, base, trees) == {
        "passes": ["tests/test_a.py::test_old"],
        "absent": ["tests/test_a.py::TestC::test_new[1]", "tests/test_b.py::test_b"],
    }


def test_pytest_a_base_summary_listing_fewer_or_more_passes_than_its_tally_shows_no_pass(tmp_path: Path):
    trees = _trees(tmp_path, {"tests/test_a.py": "def test_old():\n    pass\n"}, dict.fromkeys(["tests/test_a.py", "tests/test_b.py"], ""))
    units = ["tests/test_a.py::test_old", "tests/test_b.py::test_b"]
    for base in (_py_run([RED_LEGACY]).replace("1 failed", "1 failed, 1 passed"),
                 _py_run([RED_LEGACY], passed=("tests/test_a.py::test_old", "tests/test_a.py::test_forged")).replace("2 passed", "1 passed")):
        assert fu.unexplained("pytest", "pytest -q -rf", units, base, trees) == {"absent": ["tests/test_b.py::test_b"]}


def test_pytest_a_file_that_fails_to_collect_on_the_change_passed_on_the_base_only_if_a_test_of_it_did(tmp_path: Path):
    trees = _trees(tmp_path, dict.fromkeys(["tests/test_coll.py", "tests/test_other.py"], ""), {"tests/test_coll.py": ""})
    ran = _py_run([RED_LEGACY], passed=("tests/test_coll.py::test_x",))
    assert fu.unexplained("pytest", "pytest -q", ["tests/test_coll.py"], ran, trees) == {"passes": ["tests/test_coll.py"]}
    other = _py_run([RED_LEGACY], passed=("tests/test_other.py::test_y",))
    assert fu.unexplained("pytest", "pytest -q", ["tests/test_coll.py"], other, trees) is None


def test_pytest_a_base_output_with_two_summary_headers_blames_nothing(tmp_path: Path):
    header = "=" * 27 + " short test summary info " + "=" * 28
    trees = _trees(tmp_path, {"tests/test_a.py": "def test_a():\n    pass\n"}, {"tests/test_a.py": ""})
    base = _py_run([RED_LEGACY], passed=("tests/test_a.py::test_a",)).replace("assert False", f"assert False\n{header}", 1)
    assert fu.unexplained("pytest", "pytest -q", ["tests/test_a.py::test_a"], base, trees) is None


def test_pytest_a_git_ignored_or_outside_file_is_never_blamed(tmp_path: Path):
    units = ["tests/test_scratch.py::test_wip", "../other/test_x.py::test_x"]
    trees = _trees(tmp_path, {}, {"tests/test_scratch.py": ""}, ignored=("tests/test_scratch.py",))
    assert fu.unexplained("pytest", "pytest -q", units, _py_run([RED_LEGACY]), trees) is None


def test_pytest_a_base_run_that_stopped_early_blames_nothing(tmp_path: Path):
    trees = _trees(tmp_path, {}, {"tests/test_b.py": ""})
    assert fu.unexplained("pytest", "pytest -q -x", ["tests/test_b.py::test_b"], PY_STOPPED, trees) is None


def test_pytest_an_unreadable_base_run_blames_nothing(tmp_path: Path):
    trees = _trees(tmp_path, {}, {"tests/test_b.py": ""})
    assert fu.unexplained("pytest", "pytest -q", ["tests/test_b.py::test_b"], PY_NARROWED, trees) is None


def test_go_failing_units_are_package_and_top_level_test():
    assert fu.failing("go", GO_SUITE) == ["example.com/m/a::TestBad"]


def test_go_build_failure_is_a_bare_package_unit():
    assert fu.failing("go", GO_BUILD_FAILED) == ["example.com/m/b", "example.com/m/a::TestBad"]


def test_go_panic_keeps_the_tests_that_printed_fail():
    assert fu.failing("go", GO_PANIC) == ["example.com/m/a::TestBad", "example.com/m/a::TestPanic"]


def test_go_a_package_failing_without_a_test_name_is_a_unit_of_its_own():
    assert fu.failing("go", "panic: in init\nFAIL\texample.com/m/a\t0.005s\nFAIL\n") == ["example.com/m/a::"]


GO_MOD = "module example.com/m\n\ngo 1.22\n"


def _go_trees(tmp_path: Path, base: dict[str, str], change: dict[str, str], ignored: tuple[str, ...] = ()) -> fu.Trees:
    return _trees(tmp_path, {"go.mod": GO_MOD, **base}, {"go.mod": GO_MOD, **change}, ignored)


def _tests(*names: str) -> str:
    return "package x\n\n" + "".join(f"func {name}(t *testing.T) {{}}\n" for name in names)


def test_go_a_test_the_base_run_fails_is_explained_and_one_it_lists_passing_is_not(tmp_path: Path):
    files = {"a/a_test.go": _tests("TestBad", "TestOK", "TestSkip"), "b/b_test.go": _tests("TestB")}
    trees = _go_trees(tmp_path, files, files)
    units = ["example.com/m/a::TestBad", "example.com/m/b::TestB", "example.com/m/a::TestOK"]
    assert fu.unexplained("go", "go test ./...", units, GO_V_TWO, trees) == {
        "passes": ["example.com/m/b::TestB", "example.com/m/a::TestOK"],
    }
    assert fu.unexplained("go", "go test -v=false ./...", units, GO_SUITE, trees) is None  # no pass is listed


def test_go_a_package_or_test_not_on_the_base_and_a_build_the_change_broke(tmp_path: Path):
    base = {"a/a_test.go": _tests("TestBad"), "b/b.go": "package b\n", "b/b_test.go": _tests("TestB")}
    change = {**base, "a/new_test.go": _tests("TestNew"), "c/c_test.go": _tests("TestC")}
    units = ["example.com/m/a::TestNew", "example.com/m/c::TestC", "example.com/m/b"]
    assert fu.unexplained("go", "go test ./...", units, GO_SUITE, _go_trees(tmp_path, base, change)) == {
        "absent": ["example.com/m/a::TestNew", "example.com/m/c::TestC"], "builds": ["example.com/m/b"],
    }


def test_go_a_package_that_did_not_build_or_stopped_on_the_base_blames_nothing(tmp_path: Path):
    files = {"a/a_test.go": _tests("TestBad", "TestPanic", "TestLater"), "b/b_test.go": _tests("TestB")}
    trees = _go_trees(tmp_path, files, files)
    assert fu.unexplained("go", "go test ./...", ["example.com/m/a::TestLater"], GO_PANIC, trees) is None
    assert fu.unexplained("go", "go test ./...", ["example.com/m/b::TestB", "example.com/m/b"], GO_BUILD_FAILED, trees) is None


GO_V_FAILFAST = "=== RUN   TestBad\n    a_test.go:5: boom\n--- FAIL: TestBad (0.00s)\nFAIL\nFAIL\texample.com/m/a\t0.001s\nFAIL\n"
GO_V_REPEAT = (
    "=== RUN   TestFlaky\n    a_test.go:9: first run\n--- FAIL: TestFlaky (0.00s)\n=== RUN   TestFlaky\n"
    "--- PASS: TestFlaky (0.00s)\nFAIL\nFAIL\texample.com/m/a\t0.001s\nFAIL\n"
)
GO_V_MAIN_EXIT = "2024/01/01 00:00:00 DATABASE_URL is not set\nFAIL\texample.com/m/db\t0.003s\nFAIL\n"


def test_go_a_test_the_base_run_never_reached_is_not_a_pass_there(tmp_path: Path):
    files = {"a/a_test.go": _tests("TestBad", "TestLater")}
    trees = _go_trees(tmp_path, files, files)
    for command in ("go test -failfast ./...", "go test -failfast=1 ./..."):
        assert fu.unexplained("go", command, ["example.com/m/a::TestLater"], GO_V_FAILFAST, trees) is None


def test_go_a_test_that_failed_in_any_base_repeat_is_not_a_pass_there(tmp_path: Path):
    files = {"a/a_test.go": _tests("TestFlaky")}
    trees = _go_trees(tmp_path, files, files)
    assert fu.failing("go", GO_V_REPEAT) == ["example.com/m/a::TestFlaky"]
    assert fu.unexplained("go", "go test -count=2 ./...", ["example.com/m/a::TestFlaky"], GO_V_REPEAT, trees) is None


def test_go_a_package_whose_base_binary_exited_before_any_test_does_not_build_there(tmp_path: Path):
    files = {"db/db.go": "package db\n", "db/main_test.go": _tests("TestOpen")}
    trees = _go_trees(tmp_path, files, files)
    assert fu.unexplained("go", "go test ./...", ["example.com/m/db"], GO_V_MAIN_EXIT, trees) is None


def test_go_a_test_declared_only_in_an_ignored_file_is_never_blamed(tmp_path: Path):
    change = {"b/b_test.go": _tests("TestB"), "b/scratch_test.go": _tests("TestScratch")}
    trees = _go_trees(tmp_path, {"b/b_test.go": _tests("TestB")}, change, ignored=("b/scratch_test.go",))
    assert fu.unexplained("go", "go test ./...", ["example.com/m/b::TestScratch"], GO_SUITE, trees) is None


def test_go_a_test_the_base_skipped_is_not_a_pass_there(tmp_path: Path):
    files = {"a/a_test.go": _tests("TestOK", "TestSkip", "TestBad")}
    trees = _go_trees(tmp_path, files, files)
    units = ["example.com/m/a::TestOK", "example.com/m/a::TestSkip", "example.com/m/a::TestBad"]
    assert fu.unexplained("go", "go test -v ./...", units, GO_V_TWO, trees) == {"passes": ["example.com/m/a::TestOK"]}


GO_EXIT_LATE = "--- FAIL: TestRed (0.00s)\n    a_test.go:8: red\nFAIL\texample.com/m/a\t0.005s\nFAIL\n"
GO_EXIT_V = "=== RUN   TestEarly\nFAIL\texample.com/m/a\t0.005s\nFAIL\n"
GO_COVER = (
    "=== RUN   TestRed\n    a_test.go:9: red\n--- FAIL: TestRed (0.00s)\n=== RUN   TestLater\n"
    "--- PASS: TestLater (0.00s)\nFAIL\ncoverage: 0.0% of statements\nFAIL\texample.com/m/a\t0.004s\nFAIL\n"
)


def test_go_a_base_binary_that_exited_before_its_summary_blames_no_later_test(tmp_path: Path):
    files = {"a/a_test.go": _tests("TestRed", "TestExit", "TestLater")}
    trees = _go_trees(tmp_path, files, files)
    for base in (GO_EXIT_LATE, GO_EXIT_V):
        assert fu.unexplained("go", "go test ./...", ["example.com/m/a::TestLater"], base, trees) is None


def test_go_a_coverage_line_after_the_summary_still_reads_as_a_finished_run(tmp_path: Path):
    files = {"a/a_test.go": _tests("TestRed", "TestLater")}
    trees = _go_trees(tmp_path, files, files)
    assert fu.unexplained("go", "go test -cover ./...", ["example.com/m/a::TestLater"], GO_COVER, trees) == {
        "passes": ["example.com/m/a::TestLater"],
    }


def test_go_a_package_the_base_run_does_not_report_is_unknown_when_its_files_are_there(tmp_path: Path):
    files = {"a/a_test.go": _tests("TestBad"), "c/c_test.go": _tests("TestC")}
    trees = _go_trees(tmp_path, files, files)
    assert fu.unexplained("go", "go test ./...", ["example.com/m/c::TestC"], GO_SUITE, trees) is None


def test_go_a_build_failure_outside_the_change_or_the_module_is_never_blamed(tmp_path: Path):
    trees = _go_trees(tmp_path, {"a/a_test.go": _tests("TestBad")}, {"a/a_test.go": _tests("TestBad")})
    units = ["example.com/m/gen", "other.org/x", "other.org/x::TestX"]
    assert fu.unexplained("go", "go test ./...", units, GO_SUITE, trees) is None


GO_DB_EXIT = "2024/01/01 00:00:00 DATABASE_URL is not set\nFAIL\texample.com/m/db\t0.003s\n"
GO_CHANGE_SHOP = GO_DB_EXIT + "--- FAIL: TestPrice (0.00s)\n    p_test.go:7: bad\nFAIL\nFAIL\texample.com/m/shop\t0.001s\nFAIL\n"
GO_V_SHOP = GO_DB_EXIT + "=== RUN   TestPrice\n--- PASS: TestPrice (0.00s)\nPASS\nok  \texample.com/m/shop\t0.001s\nFAIL\n"


def test_go_a_test_the_base_lists_passing_is_blamed_beside_a_package_that_names_no_test(tmp_path: Path):
    files = {"db/db.go": "package db\n", "db/main_test.go": _tests("TestOpen"), "shop/p_test.go": _tests("TestPrice")}
    trees = _go_trees(tmp_path, files, files)
    units = fu.failing("go", GO_CHANGE_SHOP)
    assert units == ["example.com/m/db::", "example.com/m/shop::TestPrice"]
    assert fu.unexplained("go", "go test ./...", units, GO_V_SHOP, trees) == {"passes": ["example.com/m/shop::TestPrice"]}


GO_V_CLEAN = "=== RUN   TestA\n--- PASS: TestA (0.00s)\nPASS\nok  \texample.com/m/a\t0.001s\n"
GO_V_WITH_SKIP = "=== RUN   TestA\n--- PASS: TestA (0.00s)\n=== RUN   TestS\n--- SKIP: TestS (0.00s)\nPASS\nok  \texample.com/m/a\t0.001s\n"
GO_V_FINISHED_RED = "=== RUN   TestA\n--- PASS: TestA (0.00s)\n=== RUN   TestB\n--- FAIL: TestB (0.00s)\nFAIL\nFAIL\texample.com/m/a\t0.001s\nFAIL\n"


def test_go_a_package_that_names_no_test_is_blamed_only_when_the_base_listed_only_passes(tmp_path: Path):
    files = {"a/a.go": "package a\n", "a/a_test.go": _tests("TestA", "TestB", "TestS")}
    trees = _go_trees(tmp_path, files, files)
    assert fu.unexplained("go", "go test ./...", ["example.com/m/a::"], GO_V_CLEAN, trees) == {"passes": ["example.com/m/a"]}
    for base in ("ok  \texample.com/m/a\t0.001s\n", GO_V_WITH_SKIP, GO_V_FINISHED_RED, GO_V_MAIN_EXIT.replace("/db", "/a")):
        assert fu.unexplained("go", "go test ./...", ["example.com/m/a::"], base, trees) is None


GO_V_GLUED_FAIL = (
    "=== RUN   TestA\n--- PASS: TestA (0.00s)\n=== RUN   TestStale\ncache: --- FAIL: TestStale (0.00s)\n"
    "FAIL\nok  \texample.com/m/a\t0.001s\n"
)
GO_V_GLUED_SKIP = (
    "=== RUN   TestA\n--- PASS: TestA (0.00s)\n=== RUN   TestTLS\ntls handshake: --- SKIP: TestTLS (0.00s)\n"
    "PASS\nok  \texample.com/m/a\t0.001s\n"
)


def test_go_a_test_that_started_but_shows_no_result_line_on_the_base_is_not_a_clean_pass(tmp_path: Path):
    files = {"a/a.go": "package a\n", "a/a_test.go": _tests("TestA", "TestStale", "TestTLS")}
    trees = _go_trees(tmp_path, files, files)
    for base in (GO_V_GLUED_FAIL, GO_V_GLUED_SKIP):
        assert fu.unexplained("go", "go test ./...", ["example.com/m/a::"], base, trees) is None


def test_go_a_subtest_start_line_does_not_count_as_a_top_level_test(tmp_path: Path):
    files = {"a/a.go": "package a\n", "a/a_test.go": _tests("TestA")}
    trees = _go_trees(tmp_path, files, files)
    base = GO_V_CLEAN.replace("--- PASS: TestA", "=== RUN   TestA/case\n    --- PASS: TestA/case (0.00s)\n--- PASS: TestA")
    assert fu.unexplained("go", "go test ./...", ["example.com/m/a::"], base, trees) == {"passes": ["example.com/m/a"]}


def test_go_a_package_that_names_no_test_outside_the_change_is_never_blamed(tmp_path: Path):
    ignored = ("a/a.go", "a/a_test.go")
    trees = _go_trees(tmp_path, {"go.sum": ""}, {"a/a.go": "package a\n", "a/a_test.go": _tests("TestA")}, ignored=ignored)
    assert fu.unexplained("go", "go test ./...", ["example.com/m/a::", "other.org/x::"], GO_V_CLEAN, trees) is None
