"""A verify verdict is bound to one patch (pending director sign-off).

The patch is the diff from the run's base_sha to the change, outside .factory/ and less the queue's
status lines (status_line.py) and Python's bytecode (untracked.py). At verify it is
the working tree with untracked files (read through a temporary index, so the real index is never
touched); at land it is base_sha..the lane head. Both ends use the same diff flags, so a change
verified uncommitted and then committed unchanged has the same id. The binding is:

- `patch_id`: `git patch-id --stable` of that diff, which survives a reworded commit and moved
  hunks, as pstack's shipping playbook keys verdicts;
- `diff_sha256`: sha256 of the exact diff bytes, because patch-id ignores whitespace and a
  whitespace edit can change Python code;
- `head`: the commit checked out at verify, recorded for a ledger; not compared, since verify
  may run before the commit;
- `tree`: that version as a tree of git, so that the next reviewer can be shown what changed since (review.read);
- `loose`: the untracked files in it, so that a reviewer's own test, which came later, can be told from the change;
- `skipped`: untracked paths git cannot add (untracked.py), when there are any. They are in no
  patch; one that becomes readable later changes the diff, so `land` and `seal` refuse it;
- `principles`: the active, proven definitions used by verify, independent of their proof dates and examples;
- `checks`: the change paths and a fingerprint of the applicable test, lint and feature checks;
- `lock`: the examples.lock in the tree at verify (tickets.lock_id), None for a ticket with no frozen examples.

A run knows the lock it is judged by (judged_by): freeze, its undo, retire and the start of a run for a frozen ticket
each note it on the run. Verify judges nothing while the tree holds another lock or none (tickets.require_lock).

`land` and `seal` refuse when the patch differs from the latest pass verdict, when that verdict has no binding, and
when the run's examples were frozen after it. Verify writes no pass it cannot bind (runs.verdict), and it runs again
from integrate when the binding no longer holds, so a refusal always has a way forward.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from collections.abc import Sequence
from pathlib import Path

from factory_cli import status_line, untracked
from factory_cli.common import Context, FactoryError

SKIPPED_SHOWN = 20
FROZEN, UNFROZEN = "frozen", "unfrozen"  # the notes on a run that say which lock its examples have, or that it was taken off


def _last_pass(history: list) -> int:
    from factory_cli.runs import _last_pass as last  # runs imports this module
    return last(history)

_FLAGS = ("--binary", "--no-renames", "--no-ext-diff", "--no-textconv", "--no-color", "--full-index")
# the whole repository: the branch carries what the run commits beside a project's folder too
_PATHS = ("--", ":/", ":(exclude).factory")


def _git(project: Path, *args: str, env: dict[str, str] | None = None, stdin: bytes | None = None) -> bytes:
    try:
        proc = subprocess.run(["git", "-C", str(project), *args], input=stdin, capture_output=True,
                              env=env, check=True)
    except FileNotFoundError as exc:
        raise FactoryError("git_failed", "git is not installed or not on PATH") from exc
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.decode("utf-8", "replace").strip()
        raise FactoryError("git_failed", f"git {' '.join(args[:2])} failed: {detail}") from exc
    return proc.stdout


def _worktree_diff(project: Path, base: str, less: Sequence[str]) -> tuple[bytes, list[str], str]:
    """base against the working tree, untracked files included but those that less names, through a throwaway index; what was left
    out; and the whole as a tree of git."""
    holder = Path(tempfile.mkdtemp(prefix="factory-bind-"))
    env = {**os.environ, "GIT_INDEX_FILE": str(holder / "index")}
    try:
        _git(project, "read-tree", "HEAD", env=env)
        try:
            skipped = untracked.stage(project, env, less=less)
        except subprocess.CalledProcessError as exc:
            detail = exc.stderr.decode("utf-8", "replace").strip()
            raise FactoryError("git_failed", f"git cannot stage the working tree: {detail}") from exc
        diff = _git(project, "diff", "--cached", *_FLAGS, base, *_PATHS, *status_line.less(project, base), env=env)
        return diff, skipped, _git(project, "write-tree", env=env).decode("ascii").strip()
    finally:
        shutil.rmtree(holder, ignore_errors=True)


def bind(project: Path, base: str, head: str | None = None, less: Sequence[str] = ()) -> dict:
    """{patch_id, diff_sha256, head, skipped?} of base..head, or of base against the working tree when
    head is None, there with its tree and without the untracked files that less names; patch_id is None for an empty diff."""
    text, skipped, tree = (_worktree_diff(project, base, less) if head is None
                           else (_git(project, "diff", *_FLAGS, base, head, *_PATHS, *status_line.less(project, base, head)), [], ""))
    out = _git(project, "patch-id", "--stable", stdin=text).decode("utf-8").split() if text else []
    commit = head or _git(project, "rev-parse", "HEAD").decode("utf-8").strip()
    bound = {"patch_id": out[0] if out else None, "diff_sha256": hashlib.sha256(text).hexdigest(), "head": commit}
    return {**bound, **({"tree": tree} if tree else {}), **({"skipped": skipped[:SKIPPED_SHOWN]} if skipped else {})}


def judged_by(record: dict) -> str | None:
    """The lock a run is judged by, as its latest note names it. None once the lock was taken off, and for a run from
    before such notes: that one is judged by what the tree holds, as it always was."""
    for entry in reversed(record.get("history") or []):
        detail = entry.get("detail")
        if isinstance(detail, dict) and "lock" in detail:
            return detail["lock"]
    return None


def latest(record: dict) -> dict | None:
    """The binding of the latest pass."""
    history = record.get("history") or []
    index = _last_pass(history)
    return (history[index].get("detail") or {}).get("binding") if index >= 0 else None


def newer(project: Path, record: dict) -> list[str]:
    """The untracked files that came after the latest pass, such as the test of a reviewer whose runner takes none from outside the
    project. Nothing is known of them after a pass from before such notes."""
    bound = latest(record) or {}
    return sorted(set(untracked.split(project)[0]) - set(bound["loose"])) if "loose" in bound else []


def check_inputs(ctx: Context, paths: list[str]) -> dict:
    from factory_cli import config, feature_select, features

    selected = feature_select.select(features.load(ctx) or {}, paths)
    return snapshot(paths, config.load(ctx).get("checks", {}), selected)


def snapshot(paths: list[str], checks: dict, selected: dict) -> dict:
    """Only executable feature checks for this change matter. Other tickets can keep working."""
    values = [checks, selected["tests"]]
    # A newly assigned relationship cannot inherit a pass recorded before the assignment.
    if selected.get("link_checks"):
        values.append(selected["link_checks"])
    encoded = json.dumps(values, sort_keys=True, default=str).encode("ascii")
    return {"paths": paths, "digest": hashlib.sha256(encoded).hexdigest()}


def require_inputs(ctx: Context, ticket: str, checks: dict | None) -> None:
    paths = checks.get("paths") if isinstance(checks, dict) else None
    if (not isinstance(paths, list) or not all(isinstance(path, str) for path in paths)
            or checks != check_inputs(ctx, paths)):
        raise FactoryError("unbound_verdict", f"the pass for '{ticket}' does not cover the current project or feature "
                           f"checks. Run factory verify {ticket} again")


def require_plan(ctx: Context, record: dict) -> None:
    """A local scope correction can invalidate approval without changing the patch."""
    from factory_cli import runs

    if record.get("approved_plan") and not runs.approved(ctx, record):
        raise FactoryError("unbound_verdict", f"the approved scope for '{record['ticket']}' changed. "
                           f"Run factory verify {record['ticket']} again to revisit approval")


def require_rules(ctx: Context, ticket: str, bound: dict) -> None:
    """Check coverage against shared state, without running any project command."""
    from factory_cli import principle_checks

    if "diff_sha256" in bound:
        require_inputs(ctx, ticket, bound.get("checks"))
    current = principle_checks.definitions(principle_checks.show(ctx)["enforced"])
    if bound.get("principles", {}) != current:
        raise FactoryError("unbound_verdict", f"the pass for '{ticket}' does not cover the current principle checks. "
                           f"Run factory verify {ticket} again")


def check(ctx: Context, record: dict, head: str | None = None, less: Sequence[str] = (), *,
          already_merged: bool = False) -> dict:
    """Refuse unless the patch at head (or the working tree, without the untracked files that less names) is the one the latest pass
    verified, by the examples the run is judged by now."""
    bound = latest(record)
    ticket = record.get("ticket")
    if not isinstance(bound, dict) or not bound.get("diff_sha256"):
        raise FactoryError("unbound_verdict", f"run '{ticket}' has no pass verdict bound to a patch; "
                           f"run factory verify {ticket} again")
    if "lock" in bound and judged_by(record) not in (None, bound["lock"]):
        raise FactoryError("unbound_verdict", f"the examples of '{ticket}' were frozen after its last pass, so that pass was "
                           f"not judged by them; run factory verify {ticket} again")
    if not already_merged:  # Recording a completed merge still requires the exact patch and lock.
        require_plan(ctx, record)
        require_rules(ctx, ticket, bound)
    now = bind(ctx.project, str(record["base_sha"]), head, less)
    if (now["patch_id"], now["diff_sha256"]) != (bound.get("patch_id"), bound.get("diff_sha256")):
        raise FactoryError("patch_changed", f"the patch changed after verify passed ({_difference(bound, now)}); "
                           f"run factory verify {ticket} on the change as it is now")
    if "checks" in bound:
        now["checks"] = bound["checks"]
    if bound.get("principles"):
        now["principles"] = bound["principles"]
    return now


def _difference(bound: dict, now: dict) -> str:
    """What differs: the patch-id, or only the exact diff when patch-id ignores the edit (whitespace)."""
    if bound.get("patch_id") != now["patch_id"]:
        return f"verified patch-id {str(bound.get('patch_id'))[:12]}, now {str(now['patch_id'])[:12]}"
    return (f"same patch-id {str(now['patch_id'])[:12]}, but the exact diff differs, as a whitespace edit does: "
            f"verified diff sha256 {str(bound.get('diff_sha256'))[:12]}, now {now['diff_sha256'][:12]}")
