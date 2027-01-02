"""PR tending: `factory pr sync` reads the pull request of every run in integrate; `next` acts on it.

`land --remote` logs the pull request it opens. `pr sync` asks gh for each such run's pull request
(state, head, merge state, latest reviews) and its factory/verify check, and keeps the answer in
.factory/autopilot/prs.json, kernel state the agent's tools cannot write. `next` reads that file,
never the network: a run whose pull request was merged (pr_merged), is behind or in conflict with its
base (pr_behind), has changes requested or an unresolved, current review thread on its head
(pr_review; threads come from gh api graphql), or is red (pr_red) is picked again, in that order, even
at merge-ready, so `land --remote` can send it back to build or mark it landed. A run land released to
wait (WAITS) is picked when its check turns green (pr_green). A review or thread on an older head does
not count: the lane already moved past it.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from factory_cli import remote, runs, unmerged
from factory_cli.common import Context, FactoryError, file_lock, now, read_json, write_json

STORE = ("autopilot", "prs.json")
_FIELDS = "state,headRefOid,mergeStateStatus,latestReviews,reviewDecision,mergeCommit"
_THREADS = ("query($owner:String!,$name:String!,$pr:Int!){repository(owner:$owner,name:$name){pullRequest(number:$pr)"
            "{reviewThreads(first:100){pageInfo{hasNextPage} nodes{isResolved isOutdated comments(last:1){nodes{originalCommit{oid}}}}}}}}")
WAITS = ("ci_pending", "check_rerun", "merge_queued")


def pr_of(record: dict) -> int | None:
    """The pull request the run's latest event names."""
    for entry in reversed(record.get("history") or []):
        number = (entry.get("detail") or {}).get("pr") if isinstance(entry.get("detail"), dict) else None
        if isinstance(number, int):
            return number
    return None


def view(where: Path, pr: int) -> dict:
    return read(where, pr) or {}


def read(where: Path, pr: int) -> dict | None:
    """gh pr view's answer, or None when gh failed or answered no JSON object."""
    proc = remote._gh(where, "pr", "view", str(pr), "--json", _FIELDS)
    try:
        data = json.loads(proc.stdout) if proc.returncode == 0 else None
    except json.JSONDecodeError:
        data = None
    return data if isinstance(data, dict) else None


def review_on_head(data: dict) -> bool:
    """Changes requested in a latest review made on the pull request's current head."""
    head = data.get("headRefOid")
    return data.get("reviewDecision") == "CHANGES_REQUESTED" or any(
        r.get("state") == "CHANGES_REQUESTED" and isinstance(r.get("commit"), dict)
        and r["commit"].get("oid") == head for r in data.get("latestReviews") or [] if isinstance(r, dict))


def review_status(where: Path, pr: int, data: dict, head: str | None) -> tuple[str | None, int | None]:
    """Use the same review decision for landing and for waking a waiting run."""
    reviews = data.get("latestReviews")
    if (data.get("state") != "OPEN" or not head or data.get("headRefOid") != head
            or not isinstance(reviews, list) or not all(isinstance(r, dict) and r.get("state") for r in reviews)):
        return "pending", None
    if review_on_head(data):
        return "changes_requested", None
    count = threads(where, pr, head)
    if not count and (count is None or data.get("reviewDecision") not in (None, "", "APPROVED")):
        return "pending", count
    return None, count


def threads(where: Path, pr: int, head: str | None) -> int | None:
    """Unresolved, current review threads whose latest comment was made on head (gh pr view has no threads);
    None when gh failed or its answer has no thread list."""
    proc = remote._gh(where, "api", "graphql", "-F", "owner={owner}", "-F", "name={repo}", "-F", f"pr={pr}",
                      "-f", f"query={_THREADS}")
    if proc.returncode or not head:
        return None
    try:
        payload = json.loads(proc.stdout)
        page = payload["data"]["repository"]["pullRequest"]["reviewThreads"]
        nodes = page["nodes"]
        if payload.get("errors") or not isinstance(nodes, list):
            return None
        # Older responses lack pageInfo. A full page alone cannot rule out another page.
        if page.get("pageInfo", {"hasNextPage": len(nodes) >= 100})["hasNextPage"] is not False:
            return None
        count = 0
        for thread in nodes:
            if thread.get("isResolved") is True or thread.get("isOutdated") is True:
                continue
            if thread["isResolved"] is not False or thread["isOutdated"] is not False:
                return None
            comments = thread["comments"]["nodes"]
            if not isinstance(comments, list) or not comments:
                return None
            oid = comments[-1]["originalCommit"]["oid"]
            if not isinstance(oid, str) or not oid:
                return None
            count += oid == head
        return count
    except (json.JSONDecodeError, KeyError, TypeError, AttributeError):
        return None


def review_wait(data: dict, threads: int | None) -> str:
    # A thread count requires a readable review and a matching head.
    return "review_required" if threads == 0 and data.get("reviewDecision") == "REVIEW_REQUIRED" else "review_unverified"


def wait_info(pr: int, reason: str) -> dict:
    """Render only known causes. Never echo error text or instructions from the cache."""
    choices = {
        "review_required": ("reviewer", "needs approval from a reviewer. Recheck after review."),
        "review_unverified": ("agent", "has unconfirmed review evidence. Recheck access, head and threads."),
        "check_missing": ("agent", f"has no {remote.CHECK} check reported. Recheck registration and workflow setup."),
        "check_unverified": ("agent", f"has no reliable {remote.CHECK} result. Check access and job status."),
        "ci_pending": ("github", f"is waiting on GitHub. {remote.CHECK} has not finished. Recheck after CI."),
        "ci_queued": ("github", f"has {remote.CHECK} queued on GitHub. Recheck when a runner starts."),
        "ci_running": ("github", f"has {remote.CHECK} running on GitHub. Recheck when it finishes."),
        "check_rerun": ("github", f"is waiting on GitHub to rerun {remote.CHECK}. Recheck after CI."),
        "merge_queued": ("github", "is waiting for GitHub to merge. Confirm the merge on the server."),
        "unknown": ("agent", "needs a fresh observation. Recheck the pull request with factory pr sync."),
    }
    if not isinstance(reason, str) or reason not in choices:
        reason = "unknown"
    owner, step = choices[reason]
    return {"pr": pr, "reason": reason, "owner": owner, "next": f"Pull request {pr} {step}"}


_CHECK_WAITS = ("ci_pending", "ci_running", "ci_queued", "check_missing", "check_unverified")


def _red_result(entry: dict) -> tuple[str, str]:
    """Older check snapshots grouped cancellation with failure."""
    if entry.get("check_failure") == "failed":
        return "failed", "failed"
    if entry.get("check_failure") == "cancelled":
        return "cancelled", "was cancelled"
    return "unsuccessful", "failed or was cancelled"


def _review_info(entry: dict, reason: str, pending: str | None) -> dict:
    """Keep the review hold and show what can be checked independently."""
    pr = entry["pr"]
    info = wait_info(pr, reason)
    check = entry.get("check")
    if entry.get("state") != "OPEN":
        return info
    if check == "pass":
        info["check"] = {"reason": "passed", "owner": None}
        info["next"] += f" {remote.CHECK} passed."
        return info
    if check == "fail":
        cause, result = _red_result(entry)
        info["check"] = {"reason": cause, "owner": "agent"}
        step = f"{remote.CHECK} {result} on pull request {pr}. Inspect the job now."
    elif check == "pending":
        other = wait_info(pr, pending if pending in _CHECK_WAITS else "check_unverified")
        info["check"] = {"reason": other["reason"], "owner": other["owner"]}
        step = other["next"]
    else:
        return info
    info["next"] = step + (" Reviewer approval is still required." if reason == "review_required"
                           else " Review is unconfirmed. Recheck access, head and threads.")
    return info


def _wait_index(record: dict, *, include_open: bool = False) -> int | None:
    if record.get("phase") == "integrate":
        history = record.get("history") or []
        for i in range(len(history) - 1, runs._last_pass(history), -1):
            kind = history[i].get("event")
            if include_open and kind in ("merge_ready", "pr_opened"):
                return i
            if kind == "merge_ready":
                return None
            if kind in WAITS:
                return i
    return None


def waiting(record: dict) -> str | None:
    """What a run in integrate waits on since its latest pass (land --remote released it), or None."""
    index = _wait_index(record)
    return record["history"][index]["event"] if index is not None else None


def _signal(entry: dict) -> str | None:
    """The scheduler and the read-only summary give priority to the same evidence."""
    if entry.get("state") == "MERGED":
        return "pr_merged"
    if entry.get("behind"):
        return "pr_behind"
    if entry.get("review") == "pending":
        return None
    if entry.get("review") or entry.get("threads"):
        return "pr_review"
    if entry.get("check") == "fail":
        return "pr_red"
    if entry.get("check") == "pass":
        return "pr_green"
    return None


def recorded_wait(record: dict, snapshot: dict, *, authority_pending: bool = False) -> dict | None:
    """Describe the latest hold or its observed outcome. Never replay cached advice."""
    index = _wait_index(record, include_open=True)
    pr = pr_of(record) if index is not None else None
    if not pr:
        return None
    ticket, event = record["ticket"], record["history"][index]
    kind = event["event"]
    if snapshot.get("wait_events", {}).get(ticket) == index:
        if ticket in snapshot.get("kept", []):
            return wait_info(pr, "review_unverified")
        entry = snapshot.get("prs", {}).get(ticket)
        if not isinstance(entry, dict) or entry.get("pr") != pr:
            return wait_info(pr, "unknown")
        signal = _signal(entry)
        if signal == "pr_merged":
            return _outcome(entry, signal)
        if not signal:
            wait = entry.get("wait")
            if not isinstance(wait, dict) or wait.get("pr") != pr:
                wait = {}
            observed = wait.get("reason")
            if entry.get("review") == "pending":
                if entry.get("state") != "OPEN":
                    return wait_info(pr, "review_unverified")
                required = observed == "review_required" and entry.get("threads") == 0
                reason = "review_required" if required else "review_unverified"
                detail = wait.get("check")
                return _review_info(entry, reason, detail.get("reason") if isinstance(detail, dict) else None)
            if entry.get("state") == "OPEN" and entry.get("check") == "pending" and observed in _CHECK_WAITS:
                return wait_info(pr, observed)
            return wait_info(pr, "unknown")
        if entry.get("state") != "OPEN":
            return wait_info(pr, "unknown")
        if signal == "pr_green":
            if kind == "merge_queued":
                return wait_info(pr, kind)
            if kind == "merge_ready" and authority_pending:
                return {"pr": pr, "reason": "merge_authority", "owner": "director",
                        "next": f"Pull request {pr} passed {remote.CHECK}. The director decides whether to merge."}
        return _outcome(entry, signal)
    if kind in ("merge_ready", "pr_opened"):
        return wait_info(pr, "unknown")
    detail = event.get("detail") or {}
    return wait_info(pr, detail.get("wait_reason", kind if kind != "ci_pending" else "unknown"))


def _outcome(entry: dict, signal: str) -> dict:
    pr = entry["pr"]
    steps = {
        "pr_merged": "was merged. Confirm the revision and reconcile the local run.",
        "pr_behind": "is behind or conflicts with its base. Check the base and verify the reconciliation.",
        "pr_review": "has requested changes or an open thread. Inspect the review and address it.",
        "pr_red": f"failed {remote.CHECK}. Inspect the failing job before retrying.",
        "pr_green": f"passed {remote.CHECK}. Recheck the revision and merge authority before proceeding.",
    }
    step = f"Pull request {pr} {steps[signal]}"
    if signal == "pr_red" and entry.get("check_failure") != "failed":
        step = f"{remote.CHECK} {_red_result(entry)[1]} on pull request {pr}. Inspect the job before retrying."
    return {"pr": pr, "reason": signal, "owner": "agent", "next": step}


def merged_oid(data: dict, head: str | None = None) -> str | None:
    """The merge commit of a merged pull request; with head, only when it was merged at that head."""
    if data.get("state") != "MERGED" or (head and data.get("headRefOid") != head):
        return None
    commit = data.get("mergeCommit")
    return commit.get("oid") if isinstance(commit, dict) else None


def _status(where: Path, ticket: str, pr: int, heads: list[str]) -> dict | None:
    """The pull request's entry, or None when gh failed to answer for it."""
    data = read(where, pr)
    if data is None:
        return None
    head = data.get("headRefOid")
    merged = head in heads and merged_oid(data, head)
    current = bool(heads and head == heads[-1] and data.get("state") == "OPEN")
    review, count = (None, None) if merged else review_status(where, pr, data, heads[-1] if heads else None)
    checks = remote._checks(where, pr) if current else None
    check = remote._check_state(checks)
    behind = current and data.get("mergeStateStatus") in ("BEHIND", "DIRTY")
    result = {"ticket": ticket, "pr": pr, "state": "MERGED" if merged else "OPEN" if current else "UNKNOWN",
              "check": check, "review": review, "behind": behind, "threads": count}
    if check == "fail":
        result["check_failure"] = "failed" if any(item["bucket"] == "fail" for item in checks) else "cancelled"
    if not behind and review == "pending":
        pending = remote.check_wait(checks) if current and check == "pending" else None
        result["wait"] = _review_info(result, review_wait(data, count), pending)
    elif current and not behind and not review and not count and check == "pending":
        result["wait"] = wait_info(pr, remote.check_wait(checks))
    return result


def _last(path: Path) -> dict:
    try:
        last = read_json(path).get("prs", {}) if path.is_file() else {}
    except (FactoryError, OSError, AttributeError):
        return {}
    return last if isinstance(last, dict) else {}


def sync(ctx: Context) -> dict:
    """Read each integrate run's pull request. A pull request gh failed to answer for (a non-zero exit or no
    JSON) keeps the last sync's entry, listed in kept, rather than turning UNKNOWN; a gh_timeout raises."""
    found = [(r, pr_of(r)) for r in runs.list_runs(ctx) if r.get("phase") == "integrate"]
    fresh = {r["ticket"]: _status(ctx.project, r["ticket"], pr, unmerged.bound(r)) for r, pr in found if pr}
    path = ctx.state.joinpath(*STORE)
    path.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(path.parent / ".prs.lock"):
        last = _last(path)
        kept = sorted(t for t, entry in fresh.items() if entry is None)
        prs = [entry or last.get(t) for t, entry in fresh.items()]
        prs = [entry for entry in prs if isinstance(entry, dict)]
        waits = {r["ticket"]: index for r, _ in found if (index := _wait_index(r, include_open=True)) is not None}
        write_json(path, {"schema": 1, "at": now(), "kept": kept, "wait_events": waits,
                          "prs": {entry["ticket"]: entry for entry in prs}})
    return {"prs": prs, "kept": kept}


def reason(ctx: Context, record: dict) -> str | None:
    """Why next should pick this run for its pull request, or None."""
    path, pr = ctx.state.joinpath(*STORE), pr_of(record)
    if not pr or not path.is_file():
        return None
    try:
        snapshot = read_json(path)
        if record["ticket"] in snapshot.get("kept", []):
            return None  # Retained observations are not a fresh signal to resume.
        if "wait_events" in snapshot:
            # Older snapshots indexed only CI waits. A new merge-ready observation
            # supersedes earlier failures even though it ends the CI wait.
            observed = snapshot["wait_events"].get(record["ticket"])
            if observed != _wait_index(record, include_open=True) and observed != _wait_index(record):
                return None
        entry = snapshot.get("prs", {}).get(record["ticket"])
    except (FactoryError, OSError, AttributeError):
        return None
    if not isinstance(entry, dict) or entry.get("pr") != pr:
        return None
    land = (f"claim it with factory run claim {record['ticket']} --session <session>, then run "
            f"factory land {record['ticket']} --session <session> --remote")
    signal = _signal(entry)
    if signal == "pr_merged":
        return f"pr_merged: pull request {pr} was merged; {land} to mark it landed"
    if signal == "pr_behind":
        return f"pr_behind: pull request {pr} is behind or in conflict with its base; {land}, which sends it back to build"
    if signal == "pr_review":
        return (f"pr_review: changes were requested or a review thread is open on pull request {pr}; {land}, "
                "which sends it back to build")
    if signal == "pr_red":
        return f"pr_red: {remote.CHECK} {_red_result(entry)[1]} on pull request {pr}; {land}, which reruns it once or sends it back to build"
    if signal == "pr_green" and waiting(record) in ("ci_pending", "check_rerun"):
        return f"pr_green: {remote.CHECK} passed on pull request {pr}; {land} to merge it"
    return None


def register(sub: argparse._SubParsersAction) -> None:
    """Add `pr sync`."""
    parser = sub.add_parser("pr", help="tend the pull requests of runs landed with --remote")
    inner = parser.add_subparsers(dest="pr_command", required=True)
    inner.add_parser("sync", help="read each open run's pull request and its factory/verify check for next"
                     ).set_defaults(func=lambda args, ctx: sync(ctx))
