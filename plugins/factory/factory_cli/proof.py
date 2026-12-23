"""What stands in for a test that fails without the change, where there can be none (AD-9, pending director sign-off).

A pass is earned by a check that is red on the base and green on the change. A corrected sentence in a README has none, and
neither has a refactoring, so such a run parked, or the agent wrote a test about nothing. Two cases pass without one, and the
report says which: only documentation changed; or the agent says that nobody will notice the change (`verify
--same-behaviour`), and a test of the changed code is green before and after it. The second is the agent's word, so it is a
numbered line the director can strike (assume.py).
"""

from __future__ import annotations

from pathlib import Path, PurePosixPath

from factory_cli import assume, facts, fair_base, tier, verify_scope
from factory_cli.verify_examples import _Base, _git, _item
from factory_cli.verify_judge import _change_tests, _holds_limits

_DOCS = (".md", ".rst", ".adoc")
_SHOWN = 3


def _named(names: list[str]) -> str:
    return ", ".join(names[:_SHOWN]) + (f" and {len(names) - _SHOWN} more" if len(names) > _SHOWN else "")


def _changed(project: Path, start: str) -> list[str]:
    """The files changed since start. The bytecode that a test run leaves in a project without a .gitignore is none of them."""
    return [path for path in fair_base.changed_paths(project, start) if not tier._UNCOUNTED.search(path)] + _beside(project, start)


def documentation(project: Path, start: str) -> list[str]:
    """The files changed since start when every one is documentation, else none. A prompt is product, whatever its suffix."""
    files = _changed(project, start)
    return files if all(Path(path).suffix.lower() in _DOCS and not _holds_limits(path) for path in files) else []


def _beside(project: Path, start: str) -> list[str]:
    """The tracked files changed beside the project, when it is a folder of the repository: code there is no documentation."""
    prefix = _git(project, "rev-parse", "--show-prefix").strip()
    listed = _git(project, "diff", "--name-only", "--no-renames", "-z", start, "--").split("\0") if prefix else []
    return [f"../{path}" for path in listed if path and not path.startswith(prefix)]


def absent(project: Path, start: str) -> dict:
    """The evidence when no check is red on the base and green on the change."""
    docs = documentation(project, start)
    if docs:
        return _item(assume.UNTESTED, "", "skipped", f"only documentation changed ({_named(docs)})")
    files = _changed(project, start)
    tests = [path for path in files if facts.is_test(path, project)]
    return _item(assume.UNTESTED, "", "fail", "no frozen example, reproduction commit or change test failed on the base and passed"
                 f" on the change. Changed: {_named(files) or 'nothing'}; test files among them: {_named(tests) or 'none'}. A change"
                 " that nobody can notice, such as a refactoring, is verified with --same-behaviour")


def unchanged(base: _Base, evidence: list[dict], timeout: int) -> dict:
    """The evidence for a change said to keep the behaviour: a test of the changed code that is green on both sides. A test
    is of the changed code when a name or an import ties it to a changed code file (verify_scope.tied_tests): a suite that
    never touches the code is green before and after whatever the change does to it."""
    project = base.ctx.project
    code = [path for path in verify_scope.sources(project, base.sha) if PurePosixPath(path).suffix.lower() in facts.CODE]
    tied = verify_scope.tied_tests(project, code)
    stray = [path for path in _change_tests(project, base.sha) if code and path not in tied]

    def of_the_code(command: str) -> bool:
        return bool(tied or not code) and not any(path in command for path in stray)

    held = [entry["command"] for entry in evidence if entry["result"] == "skipped" and entry["command"]
            and (entry["check"] == "change-test" and of_the_code(entry["command"])
                 or entry["check"].startswith(".factory/"))]  # its tests, a refactoring's examples
    held += [entry["command"] for entry in evidence if entry["check"] == "test" and entry["result"] == "pass"
             and of_the_code(entry["command"]) and base.run(entry["command"], timeout, keep_tests=False)["code"] == 0]
    if held:
        return _item(assume.SAME, "", "skipped", f"nobody notices a difference; `{_named(list(dict.fromkeys(held)))}` passes"
                     " before and after, and no test fails without the change")
    looked = f"the tests tied to it are {_named(tied)}" if tied else "no test file is named after it or imports it"
    return _item(assume.SAME, "", "fail", f"no test of the changed code ({_named(code) or 'none changed'}) passes before and after"
                 f" the change; {looked}. Add one that holds what it does today")
