"""What stands in for a test that fails without the change, where there can be none (AD-9, pending director sign-off).

A pass is earned by a check that is red on the base and green on the change. A corrected sentence in a README has none, and
neither has a refactoring, so such a run parked, or the agent wrote a test about nothing. Two cases pass without one, and the
report says which: only documentation changed; or the agent says that nobody will notice the change (`verify
--same-behaviour`), and a test of the changed code is green before and after it. The second is the agent's word, so it is a
numbered line the director can strike (assume.py).
"""

from __future__ import annotations

from pathlib import Path

from factory_cli import assume
from factory_cli.verify_examples import _Base, _git, _item
from factory_cli.verify_judge import _holds_limits

_DOCS = (".md", ".rst", ".adoc")
_SHOWN = 3


def _named(names: list[str]) -> str:
    return ", ".join(names[:_SHOWN]) + (f" and {len(names) - _SHOWN} more" if len(names) > _SHOWN else "")


def _documentation(project: Path, start: str) -> list[str]:
    """The files changed since start when every one is documentation, else none. A prompt is product, whatever its suffix."""
    listed = (_git(project, "diff", "--name-only", "--no-renames", start, "--")
              + _git(project, "ls-files", "--others", "--exclude-standard"))
    files = sorted({path for path in listed.splitlines() if path and not path.startswith(".factory/")})
    return files if all(Path(path).suffix.lower() in _DOCS and not _holds_limits(path) for path in files) else []


def absent(project: Path, start: str) -> dict:
    """The evidence when no check is red on the base and green on the change."""
    docs = _documentation(project, start)
    if docs:
        return _item(assume.UNTESTED, "", "skipped", f"only documentation changed ({_named(docs)})")
    return _item(assume.UNTESTED, "", "fail", "no frozen example, reproduction commit or change test failed on the base and passed"
                 " on the change; one that nobody can notice, such as a refactoring, is verified with --same-behaviour")


def unchanged(base: _Base, evidence: list[dict], timeout: int) -> dict:
    """The evidence for a change said to keep the behaviour: a test of the changed code that is green on both sides."""
    held = [entry["command"] for entry in evidence if entry["result"] == "skipped" and entry["command"]
            and (entry["check"] == "change-test" or entry["check"].startswith(".factory/"))]  # its tests, a refactoring's examples
    held += [entry["command"] for entry in evidence if entry["check"] == "test" and entry["result"] == "pass"
             and base.run(entry["command"], timeout, keep_tests=False)["code"] == 0]
    if held:
        return _item(assume.SAME, "", "skipped", f"nobody notices a difference; `{_named(list(dict.fromkeys(held)))}` passes"
                     " before and after, and no test fails without the change")
    return _item(assume.SAME, "", "fail", "no test of the changed code passes before and after the change; add one that holds what"
                 " it does today")
