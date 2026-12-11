"""Tests for the H24 replay harness: labelling and flag logic. Run: python3 test_replay.py"""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import replay as r  # noqa: E402


class LabelTests(unittest.TestCase):
    def test_pytest_pass(self):
        self.assertEqual(r.label(0, "...\n739 passed, 21 skipped in 0.5s\n", "pytest")[0], "Working")

    def test_pytest_failures_with_tests_run_are_working(self):
        self.assertEqual(r.label(1, "F..\n1 failed, 2 passed in 1.0s\n", "pytest")[0], "Working")

    def test_pytest_collection_error_exit_2(self):
        self.assertEqual(r.label(2, "Interrupted: 1 error during collection\n1 error in 0.1s", "pytest")[0], "Broken")

    def test_pytest_usage_error_and_no_tests(self):
        for rc in (3, 4, 5):
            self.assertEqual(r.label(rc, "no tests ran in 0.00s", "pytest")[0], "Broken")

    def test_pytest_exit_1_zero_tests(self):
        self.assertEqual(r.label(1, "PytestConfigWarning: No files were found in testpaths", "pytest")[0], "Broken")

    def test_command_not_found(self):
        self.assertEqual(r.label(127, "bash: npx: command not found", "ava")[0], "Broken")

    def test_missing_npm_script(self):
        self.assertEqual(r.label(1, 'npm error Missing script: "build"', "ava")[0], "Broken")

    def test_ava_failures_counted(self):
        out = "  ✘ [fail]: x\n  39 tests failed\n  2 known failures\n"
        self.assertEqual(r.label(1, out, "ava")[:2], ("Working", 41))

    def test_ava_no_files(self):
        self.assertEqual(r.label(1, "  ✘ Couldn’t find any files to test", "ava")[0], "Broken")

    def test_ava_uncaught_exception_only(self):
        self.assertEqual(r.label(1, "  1 uncaught exception\n", "ava")[0], "Broken")

    def test_vitest_counts_only_tests_line(self):
        out = "\x1b[2m Test Files \x1b[22m 1 failed (1)\n      Tests  no tests\n"
        self.assertEqual(r.label(1, out, "vitest")[0], "Broken")

    def test_vitest_failures_with_tests_run(self):
        out = " Test Files  2 failed | 49 passed (51)\n      Tests  8 failed | 872 passed (880)\n"
        self.assertEqual(r.label(1, out, "vitest")[:2], ("Working", 880))

    def test_cap_before_tests_is_broken(self):
        self.assertEqual(r.label(124, "Resolving...", "pytest")[0], "Broken")

    def test_cap_with_tests_running_is_working(self):
        self.assertEqual(r.label(124, "........................ [ 10%]", "pytest")[0], "Working")


class BoundTests(unittest.TestCase):
    def test_nested_python_config(self):
        self.assertTrue(r.is_bound("tests/conftest.py", "py", None, False))

    def test_excluded_dirs(self):
        for p in ("docs/conftest.py", "examples/a/package.json", "node_modules/x/package.json"):
            self.assertFalse(r.is_bound(p, "js" if "json" in p else "py", None, False))

    def test_workflows_bound_in_full_not_root_only(self):
        self.assertTrue(r.is_bound(".github/workflows/lock.yaml", "py", None, False))
        self.assertFalse(r.is_bound(".github/workflows/lock.yaml", "py", None, True))

    def test_root_only_drops_nested_lockfiles(self):
        self.assertTrue(r.is_bound("tests/smoke/esm/package-lock.json", "js", None, False))
        self.assertFalse(r.is_bound("tests/smoke/esm/package-lock.json", "js", None, True))
        self.assertTrue(r.is_bound("package-lock.json", "js", None, True))

    def test_requirements_dir_and_recipe_path(self):
        self.assertTrue(r.is_bound("requirements/tests.in", "py", None, False))
        self.assertTrue(r.is_bound("run-tests.sh", "js", "bash run-tests.sh && npx ava", False))
        self.assertFalse(r.is_bound("source/index.ts", "js", "npx ava", False))


class FlagTests(unittest.TestCase):
    base = {"pyproject.toml": "a", "uv.lock": "b"}

    def state(self):
        return r.new_state("python -m pytest -q", dict(self.base), "Working")

    def test_no_change_no_flag(self):
        self.assertFalse(r.step(self.state(), dict(self.base), True)[0])

    def test_content_change_flags(self):
        flagged, changed = r.step(self.state(), {**self.base, "uv.lock": "c"}, True)
        self.assertEqual((flagged, changed), (True, ["uv.lock"]))

    def test_add_delete_rename_flag(self):
        for now in ({**self.base, "tox.ini": "d"}, {"pyproject.toml": "a"},
                    {"pyproject.toml": "a", "sub/uv.lock": "b"}):
            self.assertTrue(r.step(self.state(), now, True)[0])

    def test_flag_on_unbuildable_carries(self):
        s = self.state()
        self.assertTrue(r.step(s, {**self.base, "uv.lock": "c"}, False)[0])
        self.assertTrue(s["pending"])
        self.assertTrue(r.step(s, dict(self.base), True)[0])  # carried even though the hash reverted

    def test_onset(self):
        self.assertTrue(r.is_onset("Broken", "Working"))
        self.assertFalse(r.is_onset("Broken", "Broken"))
        self.assertFalse(r.is_onset("Working", "Working"))


class RecipeTests(unittest.TestCase):
    def test_ky_strips_lint_and_typecheck(self):
        pkg = {"scripts": {"test": "xo && npm run build && tsc --project tsconfig.test.json && ava"}}
        with mock.patch.object(r, "git_bytes", return_value=b'{"compilerOptions": {"noEmit": true}}'):
            self.assertEqual(r.js_recipe(pkg, "ky", Path("."), "x"), "npm run build && npx ava")

    def test_axios_expands_test_script_and_uses_unit_project(self):
        pkg = {"scripts": {"test": "npm run test:vitest", "test:vitest": "vitest run"}}
        self.assertEqual(r.js_recipe(pkg, "axios", Path("."), "x"), "npx vitest run --project unit")

    def test_no_test_script(self):
        self.assertIsNone(r.js_recipe({"scripts": {}}, "ky", Path("."), "x"))

    def test_node_range(self):
        self.assertTrue(r.satisfies(22, ">=18"))
        self.assertFalse(r.satisfies(22, "^20"))
        self.assertTrue(r.satisfies(20, "^18 || ^20"))


if __name__ == "__main__":
    unittest.main()
