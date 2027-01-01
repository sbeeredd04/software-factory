"""What stands in for a test that fails without the change, where there can be none (AD-9, pending director sign-off).

A pass is earned by a check that is red on the base and green on the change. A corrected sentence in a README has none, and
neither has a refactoring, so such a run parked, or the agent wrote a test about nothing. Two cases pass without one, and the
report says which: only documentation changed; or the agent says that nobody will notice the change (`verify
--same-behaviour`), and a test of the changed code is green before and after it. The second is the agent's word, so it is a
numbered line the director can strike (assume.py).
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from factory_cli import assume, facts, fair_base, tally, tier, verify_scope
from factory_cli.common import git_names
from factory_cli.verify_examples import _Base, _item
from factory_cli.verify_judge import _holds_limits, _own_tests

_DOCS = (".md", ".rst", ".adoc")
_SHOWN = 3
_REFACTOR = " If behaviour is unchanged, use --same-behaviour and test the changed code before and after the edit"


def _named(names: list[str]) -> str:
    return ", ".join(names[:_SHOWN]) + (f" and {len(names) - _SHOWN} more" if len(names) > _SHOWN else "")


def _changed(project: Path, start: str) -> list[str]:
    """The files changed since start. The bytecode that a test run leaves in a project without a .gitignore is none of them."""
    return [path for path in fair_base.changed_paths(project, start) if not tier._UNCOUNTED.search(path)] + _beside(project, start)


def only_documents(project: Path, files: list[str]) -> bool:
    """A prompt is product, whatever its suffix."""
    return all(Path(path).suffix.lower() in _DOCS and not _holds_limits(path, project) for path in files)


def documentation(project: Path, start: str) -> list[str]:
    """The files changed since start when every one is documentation, else none."""
    files = _changed(project, start)
    return files if only_documents(project, files) else []


def _beside(project: Path, start: str) -> list[str]:
    """The tracked files changed beside the project, when it is a folder of the repository: code there is no documentation."""
    return [path for path in git_names(project, "diff", "--name-only", "--no-renames", "-z", start, "--") if path.startswith("../")]


def absent(project: Path, start: str, lay: frozenset[str] = frozenset()) -> dict:
    """The evidence when no check is red on the base and green on the change. lay: the tests that are not the run's own."""
    docs = documentation(project, start)
    if docs:
        return _item(assume.UNTESTED, "", "skipped", f"only documentation changed ({_named(docs)})")
    files = _changed(project, start)
    tests = [path for path in files if facts.is_test(path, project) and path not in lay]
    old = [path for path in files if path in lay]
    inside = [path for path in files if verify_scope.inline_tests(project, path, start) is not None]
    return _item(assume.UNTESTED, "", "fail", "Use a test that fails before this change and passes now. "
                 "No frozen example, reproduction commit or change test failed on the base and passed"
                 f" on the change. Changed: {_named(files) or 'nothing'}; test files among them: {_named(tests) or 'none'}."
                 + (f" {_named(old)} lay there untracked before the run began and is no test of its change." if old else "")
                 + (f" A test inside a source file ({_named(inside)}) goes back with the code on the base side and shows nothing:"
                    " put it in a file of its own, as tests/<name>.rs or src/tests.rs." if inside else "")
                 + _REFACTOR)


def direct_script(command: str, paths: list[str]) -> str | None:
    """A literal changed path in a simple Python invocation. For explanation only, never to select a test."""
    match = re.fullmatch(r"""python3? +(?:-B +)?(['"]?)([\w./ -]+\.py)\1""", command)
    if not match:
        return None
    quote, script = match.groups()
    if script.startswith(("-", "/")) or (" " in script and not quote):
        return None
    path = script.removeprefix("./")
    return path if path in paths and ".." not in PurePosixPath(path).parts else None


def explain_script(project: Path, missing: dict, paths: list[str], lay: frozenset[str], evidence: list[dict]) -> None:
    """Only the explanation changes. A configured script can itself be product code."""
    for item in evidence:
        if item["check"] != "test" or item["result"] != "pass":
            continue
        path = direct_script(item["command"], paths)
        if path and path not in lay and not facts.is_test(path, project):
            missing["detail"] = (
                "Project check passed. Still no proof of a base failure. "
                + "Evidence: " + missing["detail"].removesuffix(_REFACTOR)
                + f" {path} is not a recognized change test. A wrapper can fail just because the script is absent."
                " Keep the assertion in the example at a vacant path, with the same bytes on both revisions."
                " Edit a recognized test already run or, at fresh intake, freeze the assertion itself before coding"
            )
            return


def unchanged(base: _Base, evidence: list[dict], timeout: int) -> dict:
    """The evidence for a change said to keep the behaviour: a test of the changed code that is green on both sides. A test
    is of the changed code when a name or an import ties it to a changed code file (verify_scope.tied_tests), or when it
    stands in that file and did not change with it: a suite that never touches the code is green before and after whatever
    the change does to it. Where no code changed there is nothing to tie a test to, and the claim stands by itself."""
    project = base.ctx.project
    code = [path for path in verify_scope.sources(project, base.sha) if PurePosixPath(path).suffix.lower() in facts.CODE]
    if not code:
        return _item(assume.SAME, "", "skipped", f"nobody notices a difference; no code changed ({_named(_changed(project, base.sha))}),"
                     " so no test is tied to it")
    inside = {path: verify_scope.inline_tests(project, path, base.sha) for path in code}
    tied = verify_scope.tied_tests(project, code) + [path for path, same in inside.items() if same]
    stray = [path for path in _own_tests(base) if path not in tied]

    def of_the_code(command: str) -> bool:
        return bool(tied) and not any(path in command for path in stray)

    def also_passed(command: str) -> bool:
        before = base.run(command, timeout, keep_tests=False, check=True)
        return before["code"] == 0 and not tally.empty_reason(before)

    held = [entry["command"] for entry in evidence if entry.get("passed_both")
            and (entry["check"] != "change-test" or of_the_code(entry["command"]))]
    held += [entry["command"] for entry in evidence if entry["check"] == "test" and entry["result"] == "pass"
             and of_the_code(entry["command"]) and also_passed(entry["command"])]
    if held:
        return _item(assume.SAME, "", "skipped", f"nobody notices a difference; `{_named(list(dict.fromkeys(held)))}` passes"
                     " before and after, and no test fails without the change")
    looked = f"the tests tied to it are {_named(tied)}" if tied else "no test file is named after it, and no import in one ends at it"
    rewritten = [path for path, same in inside.items() if same is False]
    looked += f"; the tests inside {_named(rewritten)} changed with the code, so they do not say what it did" if rewritten else ""
    return _item(assume.SAME, "", "fail", f"no test of the changed code ({_named(code)}) passes before and after the change;"
                 f" {looked}. Add one that holds what it does today")
