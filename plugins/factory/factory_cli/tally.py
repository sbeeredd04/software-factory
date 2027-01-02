"""How many tests a run passed, failed and skipped, read from what the runner printed.

An exit code tells red from green and nothing else: a run in which every test was skipped is green, and so is one that
collected none. Whoever has to know more asks here. pytest, unittest, node --test, jest, vitest, mocha, cargo test and go test
are read, each by the summary it prints itself; go test names single tests only with -v, and counts packages without. Of
any other output nothing is said (None), and the exit code is all there is.
"""

from __future__ import annotations

import re
from typing import NamedTuple


class Tally(NamedTuple):
    passed: int
    failed: int
    skipped: int  # skipped, expected to fail, or still to do: collected and not held to pass
    unloaded: int = 0  # files or packages that could not be loaded or built, and tests whose set-up broke

    @property
    def red(self) -> int:
        return self.failed + self.unloaded


_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_PYTEST = re.compile(r"^=*\s*(no tests ran|\d+ (?:passed|failed|skipped|deselected|xfailed|xpassed|errors?|warnings?)(?:, \d+ [a-z]+)*)"
                     r" in \d+(?:\.\d+)?s\b", re.M)
_PYTEST_WORDS = {"passed": 0, "failed": 1, "skipped": 2, "xfailed": 2, "xpassed": 2, "error": 3, "errors": 3}
_UNITTEST = re.compile(r"^Ran (\d+) tests? in \S+s\s*\n\s*\n(?:OK|FAILED|NO TESTS RAN)(?: \((.*)\))?", re.M)
_UNITTEST_WORDS = {"failures": 1, "errors": 1, "unexpected successes": 1, "skipped": 2, "expected failures": 2}
_NODE = re.compile(r"^(?:\N{INFORMATION SOURCE}|#) (pass|fail|cancelled|skipped|todo) (\d+)\s*$", re.M)
_NODE_WORDS = {"pass": 0, "fail": 1, "cancelled": 1, "skipped": 2, "todo": 2}
_JS = re.compile(r"^\s*(Tests|Test Suites|Test Files):?\s+(.*(?:\d+ total|\(\d+\)))\s*$", re.M)  # jest, and vitest's (n)
_JS_WORDS = {"passed": 0, "failed": 1, "skipped": 2, "todo": 2}
_JS_NONE = re.compile(r"^No tests? (?:files )?found", re.M)
_MOCHA = re.compile(r"^\s*(\d+) (passing|failing|pending)\b", re.M)
_MOCHA_WORDS = {"passing": 0, "failing": 1, "pending": 2}
_CARGO = re.compile(r"^test result: \w+\. (\d+) passed; (\d+) failed; (\d+) ignored", re.M)
_GO_TEST = re.compile(r"^--- (PASS|FAIL|SKIP): ", re.M)
_GO_PACKAGE = re.compile(r"^(ok  |FAIL|\?   )\t\S+(.*)$", re.M)
_GO_WORDS = {"PASS": 0, "FAIL": 1, "SKIP": 2}
_COUNT = re.compile(r"(\d+) ([a-z]+)")


def _sum(pairs: list[tuple[str, str]], words: dict[str, int]) -> Tally:
    """The counts of (number, word) pairs, each in the column that words gives its word; a word it does not know counts nothing."""
    found = [0, 0, 0, 0]
    for count, word in pairs:
        if word in words:
            found[words[word]] += int(count)
    return Tally(*found)


def _pytest(text: str) -> Tally | None:
    lines = _PYTEST.findall(text)
    return _sum([pair for line in lines for pair in _COUNT.findall(line)], _PYTEST_WORDS) if lines else None


def _unittest(text: str) -> Tally | None:
    runs = _UNITTEST.findall(text)
    if not runs:
        return None
    totals = []
    for ran, said in runs:
        rest = _sum([(count, word) for word, count in re.findall(r"([a-z][a-z ]*)=(\d+)", said)], _UNITTEST_WORDS)
        # A class or module setup can skip before any test starts. Count each run separately.
        totals.append(rest._replace(passed=max(0, int(ran) - rest.failed - rest.skipped)))
    return Tally(*map(sum, zip(*totals)))


def _node(text: str) -> Tally | None:
    lines = _NODE.findall(text)
    return _sum([(count, word) for word, count in lines], _NODE_WORDS) if any(word == "pass" for word, _count in lines) else None


def _js(text: str) -> Tally | None:
    """jest and vitest count tests, and files beside them: a file that could not be loaded holds no test that failed."""
    lines = _JS.findall(text)
    if not lines:
        return Tally(0, 0, 0) if _JS_NONE.search(text) else None
    tests = _sum([pair for name, said in lines if name == "Tests" for pair in _COUNT.findall(said)], _JS_WORDS)
    files = _sum([pair for name, said in lines if name != "Tests" for pair in _COUNT.findall(said)], _JS_WORDS)
    return tests._replace(unloaded=0 if tests.failed else files.failed)


def _mocha(text: str) -> Tally | None:
    lines = _MOCHA.findall(text)
    return _sum(lines, _MOCHA_WORDS) if any(word == "passing" for _count, word in lines) else None


def _cargo(text: str) -> Tally | None:
    lines = _CARGO.findall(text)
    return Tally(*(sum(int(line[at]) for line in lines) for at in range(3))) if lines else None


def _go(text: str) -> Tally | None:
    """Single tests where -v names them. Without it go test names only the failed ones, so the packages are counted: one
    that ended ok passed, whatever it skipped. A package with no test counts nothing, one that did not build is unloaded."""
    packages = _GO_PACKAGE.findall(text)
    if not packages:
        return None
    ran = [(word, rest) for word, rest in packages if word != "?   " and "[no test" not in rest]
    unloaded = sum(1 for _word, rest in ran if "[build failed]" in rest or "[setup failed]" in rest)
    if "=== RUN" in text:
        return _sum([("1", word) for word in _GO_TEST.findall(text)], _GO_WORDS)._replace(unloaded=unloaded)
    return Tally(sum(1 for word, _rest in ran if word == "ok  "), sum(1 for word, _rest in ran if word == "FAIL") - unloaded, 0, unloaded)


_READERS = (_pytest, _unittest, _node, _js, _mocha, _cargo, _go)


def read(output: str) -> Tally | None:
    """What the runners in this output counted, added up; None when none of them printed a summary that can be read."""
    text = _ANSI.sub("", output or "")
    found = [tally for tally in (reader(text) for reader in _READERS) if tally is not None]
    return Tally(*map(sum, zip(*found))) if found else None


def of(run: dict) -> Tally | None:
    """The tally of one run of verify_shell."""
    return read(run.get("output") or "")


def said(found: Tally) -> str:
    words = zip(found, ("passed", "failed", "skipped", "not loaded"))
    return ", ".join(f"{count} {word}" for count, word in words if count) or "no test ran"


def empty_reason(run: dict) -> str | None:
    """Identify a completed runner summary with no passes or failures. Unknown output keeps its exit status."""
    counts = of(run)
    return said(counts) if counts and not counts.passed and not counts.red else None


def unearned(base: dict, head: dict, same_tests: bool = False) -> str | None:
    """Why a run that is red on the base and green on the change shows no test that fails without the change and passes
    with it. None when it shows one, and when a summary cannot be read: then the exit codes are all there is. same_tests:
    both sides ran the same test files, so more of them must pass on the change; a whole suite is green too when the
    tests of the change are skipped and the others pass."""
    before, now = of(base), of(head)
    if now and not now.passed:
        return f"no test passed on the change ({said(now)})"
    if before and not before.red:
        return f"no test failed on the base, which is red for another reason (exit {base['code']}; {said(before)})"
    if same_tests and before and now and now.passed <= before.passed:
        return f"no more tests pass on the change than on the base ({now.passed} and {before.passed})"
    return None
