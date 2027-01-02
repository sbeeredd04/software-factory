"""`factory land`: merge a verified lane into the integration branch; done means landed.

Approved by the director, 2026-12-13 (ARCHITECTURE.md AD-8). A run verified in a lane (AD-4) leaves integrate only
through land. Any other run ends another way (ending.py), and land refuses and names it: into the branch a repository
starts from the kernel merges nothing (unmerged.lands), and a spike has nothing to land. Land takes the lane's committed head and merges it with --no-ff --no-commit in the
worktree that has the integration branch checked out (normally the main checkout), so the merged
tree is checked before the branch moves. The check is the T1 set on the merged tree (every done
ticket's frozen examples and this ticket's own) plus the tests of every mapped feature the merge
touches (AD-17) and the proven principle commands, a red one compared with the tip before the merge. These runs happen under the watch of
leftovers.py, so what the tests write in that checkout is put back before the merge is committed or
aborted, and a file they make there is noted and stops no later landing. All green: the merge commit is
made, a `landed` event names it, and the run moves through report to done. A conflict aborts
the merge and parks the run with the conflicting files. A red check aborts it and sends the run
back to build as a failed verify would (attempts +1, parked when the budget is spent).

One lock in the shared state serializes lands, and a run is marked done before the lock is
released, so the next land's T1 set already holds it. A journal names the merge in flight: the
next land aborts a merge that a killed land left behind, and refuses one that land did not start.

Unattended landing is remote-only (land_approve.remote_only): a local land of such a run merges
nothing. With a remote it refuses (remote_required) so the merge goes through the pull request and
branch protection (remote.py), and a local merge of the lane does not count; with none it records
merge-ready, and only the director's merge commit then lands it, as landed externally. Any other run
whose lane head the integration branch already holds lands as landed externally too.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from factory_cli import (
    ask, assume, binding, config, ending, fair_base, feature_evidence, feature_select, findings, ignored, intent, land_approve,
    lanes, leftovers, principle_checks, queue_local, regress, remote, runs, status_line, tickets, trailers, unmerged, verify_run,
)
from factory_cli.common import LIVE, Context, FactoryError, file_lock, git_names, read_json, worktrees, write_json
from factory_cli.verify_shell import item

KERNEL_STATE = (".factory/authority.toml", *(f".factory/{name}" for name in LIVE))  # the director's grants, and the kernel's own
LOCK = "land.lock"
JOURNAL = "land.json"


def merge_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--expect-merge", nargs=4, action="append", metavar=("BRANCH", "HEAD", "INTO", "TIP"),
                        help="restrict this attended local merge to two branch names and their full commit IDs. Grants no approval")


def expectation(args: argparse.Namespace) -> list[str] | None:
    if not args.expect_merge:
        return None
    if len(args.expect_merge) != 1 or getattr(args, "approve", False) or getattr(args, "remote", False):
        raise scope_error()
    return args.expect_merge[0]


def scope_error() -> FactoryError:
    return FactoryError("merge_scope_changed", "--expect-merge requires one matching pair of local branches and full "
                        "commit IDs for an attended merge without a remote. Keep the restriction and review the current pair before retrying.")


def _require_pair(ctx: Context, ticket: str, plan: dict, tip: str, *, staged: bool = False) -> None:
    """Recheck both checkouts under the landing lock, including after project checks."""
    expected = plan.get("expected")
    if expected is None:
        return
    branch, head, into = plan["branch"], plan["head"], plan["into"]

    def checkout(where: Path) -> list[str]:
        return _out(where, "rev-parse", "HEAD", "--symbolic-full-name", "HEAD").splitlines()

    if (expected != [branch, head, into, tip] or land_approve.remote_only(ctx, ticket)
            or land_approve.has_remote(ctx)
            or checkout(ctx.project) != [head, f"refs/heads/{branch}"]
            or checkout(plan["target"]) != [tip, f"refs/heads/{into}"]
            or (staged and _merge_head(plan["target"]) != head)):
        raise scope_error()


def _git(where: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    try:
        proc = subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True,
                              errors="surrogateescape")
    except FileNotFoundError as exc:
        raise FactoryError("git_failed", "git is not installed or not on PATH") from exc
    if check and proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise FactoryError("git_failed", f"git {' '.join(args)} failed in {where}: {detail}")
    return proc


def _out(where: Path, *args: str) -> str:
    return _git(where, *args).stdout.strip()


def _ancestor(where: Path, older: str, newer: str) -> bool:
    return _git(where, "merge-base", "--is-ancestor", older, newer, check=False).returncode == 0


def _merge_head(where: Path) -> str | None:
    proc = _git(where, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False)
    if proc.returncode != 0:
        return None
    return proc.stdout.strip() or None


def _abort(where: Path, check: bool = True) -> None:
    """git merge --abort after a stat refresh: a fair-base window rewrote files with the same bytes."""
    _git(where, "update-index", "-q", "--refresh", check=False)
    _git(where, "merge", "--abort", check=check)


def _dirty(where: Path) -> list[str]:
    """What the tree holds and HEAD does not, outside .factory/ and named from the checkout as everywhere else: edits,
    and the untracked files a change can contain (untracked.py)."""
    return fair_base.changed_paths(where, "HEAD")


def integration_checkout(ctx: Context, into: str) -> Path:
    """The project in the worktree that has the integration branch checked out. Where none has, the step that works from
    here: the main checkout can be switched only while the run's branch is in a lane, not while it holds that branch itself."""
    for place, branch in worktrees(ctx.project):
        if branch == into:
            return place
    add = f"open a worktree of it (git worktree add <path> {into})"
    step = f"switch the main checkout to {into} when no other session works there, else {add}" if ctx.lane else add
    raise FactoryError("no_integration_checkout", f"no worktree has {into} checked out, and land merges in one: {step}, then land again")


def _prepare(ctx: Context, ticket: str, session: str, merges: bool = True) -> dict:
    """Refuse before any merge unless the run is in integrate and the lane's change is committed. merges: a local merge is
    asked for, which needs the integration branch checked out in one place and the run's branch in another."""
    record = runs.load(ctx, ticket)
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{ticket}'")
    runs._check_session(ctx, ticket, session)
    if record["phase"] != "integrate":
        raise FactoryError("wrong_phase",
                           f"run '{ticket}' is in {record['phase']}; factory land runs after verify passes (phase integrate)")
    if ending.spike(ctx, ticket):
        raise FactoryError("nothing_to_land", f"'{ticket}' is a spike, so there is nothing to land: "
                           f"{ending.advice(ctx, record, session)}")
    into, tip = unmerged.into(ctx)
    branch = unmerged.checked_out(ctx)
    if merges:
        _refuse_other_end(ctx, record, session, into)
    if merges and branch == into != record.get("branch"):  # a switch would take the integration branch out of its checkout
        raise FactoryError("not_a_lane", f"this checkout has {into} checked out, where land merges, so the run's branch needs a "
                           f"checkout of its own: {runs.lane_step(ctx, ticket, session)}, then factory land {ticket} --session "
                           f"{session}")
    unmerged.require_branch(ctx, record)  # which branch, where it is, and the step that works from here
    fair_base.recover(ctx)  # else the files a killed base run left at the base look like uncommitted work
    dirty = _dirty(ctx.project)
    if dirty:
        raise FactoryError("lane_dirty", ending.pending(dirty))
    ignored.refuse(ctx, record, session)  # code the change imports and git ignores is in no commit either
    head = _out(ctx.project, "rev-parse", "HEAD")
    if _ancestor(ctx.project, head, str(record["base_sha"])):
        raise FactoryError("nothing_to_land", f"the lane has no commit past the run's base {str(record['base_sha'])[:12]}; "
                           "commit the change, then land")
    _refuse_kernel_state(ctx, record, tip or into, head)  # the tip: the branch may be on the remote only
    external = merges and land_approve.contained(ctx, head, into)
    bound = binding.check(ctx, record, head, already_merged=external)
    findings.refuse_open(record)
    # A changed ruling cannot reopen a merge that already contains the exact verified patch.
    if not external or assume.unheld(record):
        assume.refuse_struck(ctx, record)
    plan = {"binding": bound, "into": into, "branch": branch, "head": head, "external": external,
            "trailers": trailers.lines(ctx, record, head)}
    if merges and not external:
        plan["passed_features"] = feature_evidence.passed_commands(record, tickets.lock_id(ctx, ticket))
    return plan


def _refuse_kernel_state(ctx: Context, record: dict, into: str, head: str) -> None:
    """Refuse a lane that would bring a change of the director's grants, kernel state or another run's record into the
    integration branch, when this run made it or a verified one that it builds on. What into lacks and another shared branch
    holds, such as the one the lane was cut from, is not the lane's. A commit made on the run's branch before begin is, so
    the change starts where the branch left the shared ones."""
    lane, own = ctx.project, f".factory/runs/{record['ticket']}.json"
    brought = git_names(lane, "diff", "--name-only", "--no-renames", "-z", f"{into}...{head}")
    hits = [path for path in brought if path.startswith(KERNEL_STATE) and path != own]
    if not hits:
        return
    below = [(runs.load(ctx, held["ticket"]) or {}, held["branch"]) for held in unmerged.held(ctx, record["ticket"], head)]
    made: set[str] = set()
    for run, tip in ((record, head), *below):
        fork = _git(lane, "merge-base", into, tip, check=False).stdout.strip() or run["base_sha"]
        start = unmerged.own_start(ctx, {**run, "base_sha": fork}, tip)
        made.update(git_names(lane, "diff", "--name-only", "--no-renames", "-z", start, tip))
    hits = [path for path in hits if path in made]
    if hits:
        raise FactoryError("kernel_state_in_lane", (
            f"the lane's commits change files that are the director's or the kernel's: {', '.join(hits[:5])}; "
            f"take those changes out of the lane's commits, then run factory verify {record['ticket']} and land again"))


def _recover(ctx: Context, target: Path) -> str | None:
    """Abort a merge a killed land left in target; refuse a merge that land did not start."""
    journal = ctx.state / "cache" / JOURNAL
    started = read_json(journal).get("lane_head") if journal.is_file() else None
    pending = _merge_head(target)
    aborted = None
    if pending and pending == started:
        _abort(target)
        aborted, pending = pending, None
    journal.unlink(missing_ok=True)
    if pending:
        raise FactoryError("merge_in_progress", f"{target} has a merge in progress that land did not start; "
                           "finish it or run git merge --abort there, then land again")
    return aborted


def _require_clean(ctx: Context, target: Path, into: str) -> None:
    queue_dir = str((config.load(ctx).get("queue") or {}).get("dir", "backlog"))
    # the local queue's status write-back edits ticket files directly in the queue folder; only
    # those are exempt, and git merge still refuses on its own if a lane changes one of them
    dirty = [path for path in _dirty(target) if not queue_local.exempt(ctx, queue_dir, path)]
    staged = _git(target, "diff", "--cached", "--quiet", check=False).returncode != 0
    if dirty or staged:
        listed = ending.pending_names(dirty) or "staged changes"
        raise FactoryError("integration_dirty", f"the {into} checkout {target} has uncommitted changes outside "
                           f".factory/ ({listed}). Preserve unrelated edits. Retry land once the owner has "
                           "cleared this checkout for integration.")


def _checks(tctx: Context, ticket: str, tip: str, timeout: int, passed_features: set[tuple[str, str]]) -> list[dict]:
    """T1 on the merged tree, this ticket included, then the affected features (AD-17) and the whole suite when it is quick."""
    active, pending = regress.partition(tctx, exclude=(ticket,))
    own = [ticket] if (tickets.ticket_dir(tctx, ticket) / tickets.LOCK_NAME).is_file() else []
    bad = regress.mismatched(tctx, active + pending + own)
    if bad:
        return [item("regress-lock", "factory regress", "fail", "; ".join(bad))]
    base, limit = verify_run._Base(tctx, ticket, tip), min(verify_run.EXAMPLE_TIMEOUT, timeout)
    evidence = regress.run_cases(tctx, active, limit, base, pending) + regress.run_cases(tctx, own, limit)  # its own must hold
    for row in feature_select.verify_evidence(tctx, base, timeout):
        # The tip may lack code supplied by this lane. A red tip cannot erase a pass on the verified patch.
        if row["result"] == "inconclusive" and (row["check"], row["command"]) in passed_features:
            row.update(result="fail", detail=f"passed on the verified lane, failed on the merge. {row['detail']}")
        evidence.append(row)
    return evidence + (verify_run._quick_suite(tctx, base, timeout, {}) if verify_run._outcome(evidence) == "pass" else [])


def _merge(ctx: Context, ticket: str, session: str, plan: dict, tip: str, timeout: int) -> dict:
    """Merge without committing, check the merged tree, then commit or abort."""
    target, head = plan["target"], plan["head"]
    tctx = Context(project=target, plugin_root=ctx.plugin_root, home=ctx.state.parent)
    leftovers.make_room(tctx, head)
    merged = _git(target, "merge", "--no-ff", "--no-commit", head, check=False)
    if _merge_head(target) != head:
        raise FactoryError("merge_refused", f"git merge refused in {target}: {(merged.stderr or merged.stdout).strip()}")
    conflicts = git_names(target, "diff", "--name-only", "-z", "--diff-filter=U")
    if merged.returncode != 0 or conflicts:
        _abort(target)
        retry = ("request fresh approval for the revised pair" if plan.get("expected") else f"land {ticket} again")
        question = ask.render(
            f"merge {plan['into']} into {plan['branch']} and resolve the conflict in "
            f"{', '.join(conflicts) or 'the merge'}, then {retry}",
            "none", f"{plan['into']} is untouched; the resolution is one more commit on {plan['branch']}",
            f"{ticket} stays parked; other tickets go on", f"resolve the conflict and {retry}?")
        runs.advance(ctx, ticket, "parked", session, "land conflict", question)
        return {"landed": False, "conflicts": conflicts, "evidence": []}
    rules = plan["binding"].get("principles", {})
    commands = [(pid, rule["command"]) for pid, rule in rules.items() if "command" in rule]
    staged = _out(target, "write-tree")
    evidence: list[dict] = []
    with leftovers.watched(tctx, evidence):
        evidence.extend(_checks(tctx, ticket, tip, timeout, plan["passed_features"]))
    # A test can write a product file. Restore it before each independent comparison.
    for pid, command in commands:
        binding.require_rules(ctx, ticket, plan["binding"])
        principle_checks.require_command(tctx, command)
        with leftovers.watched(tctx, evidence):
            name = f"{principle_checks.PREFIX}{pid}"
            # Compare with the tip's own tests. A new fixture can make the old product fail.
            base = verify_run._Base(tctx, ticket, tip)
            evidence.append(principle_checks.command_item(target, name, command, base, timeout, keep_tests=False))
    observed = _out(target, "write-tree")
    if staged != observed:
        if _merge_head(target) == head:
            _abort(target, check=False)
            if _merge_head(target) == head and _out(target, "rev-parse", "HEAD") == tip:
                # Restored worktree bytes can disagree with the index a check wrote. Retry abort on the original index.
                _git(target, "read-tree", staged)
                _abort(target)
        raise FactoryError("tree_changed", f"a check changed the proposed merge index. Inspect tree {observed} before retrying")
    evidence.extend(principle_checks.landing_evidence(target, tip, rules))
    outcome = verify_run._outcome(evidence)
    if outcome != "pass":
        _require_pair(ctx, ticket, plan, tip, staged=True)
        _abort(target)
        # A proof can also change while the checks run on a merge we are about to reject.
        with intent.rule_lock(ctx):
            binding.require_rules(ctx, ticket, plan["binding"])
            runs.land_failed(ctx, ticket, session, outcome, {"evidence": evidence, "into": plan["into"], "tip": tip})
        return {"landed": False, "conflicts": [], "evidence": evidence}
    runs._check_session(ctx, ticket, session, own=True)  # the checks ran long: another session may have taken the run over
    body = "\n".join(plan["trailers"])
    subject = f"Merge {plan['branch']} ({ticket}) into {plan['into']}"
    with intent.rule_lock(ctx):
        binding.require_rules(ctx, ticket, plan["binding"])
        current = runs._require(ctx, ticket)
        assume.refuse_struck(ctx, current)
        binding.require_plan(ctx, current)
        _require_pair(ctx, ticket, plan, tip, staged=True)
        committed = _git(target, "commit", "-q", "-m", subject, "-m", body, check=False)
    if committed.returncode != 0:
        _abort(target, check=False)
        raise FactoryError("commit_failed", f"the merge commit failed in {target}: {(committed.stderr or committed.stdout).strip()}")
    return {"landed": True, "merge": _out(target, "rev-parse", "HEAD"), "conflicts": [], "evidence": evidence}


def _attempt(ctx: Context, ticket: str, session: str, plan: dict, tip: str, timeout: int) -> dict:
    target, head = plan["target"], plan["head"]
    _require_clean(ctx, target, plan["into"])
    journal = ctx.state / "cache" / JOURNAL
    write_json(journal, {"schema": 1, "ticket": ticket, "lane_head": head, "into": plan["into"], "tip": tip})
    try:
        return _merge(ctx, ticket, session, plan, tip, timeout)
    except BaseException:
        if _merge_head(target) == head:
            _abort(target, check=False)
        raise
    finally:
        if _merge_head(target) != head:  # else the next land finds the merge and knows it for its own
            journal.unlink(missing_ok=True)


def _prior_landing(ctx: Context, ticket: str, plan: dict, tip: str) -> dict:
    """A killed local landing may have saved the receipt before advancing to report."""
    prior = lanes.landing_receipt(runs.load(ctx, ticket))
    merge = prior.get("merge")
    if (merge and not prior.get("pr") and prior.get("into") == plan["into"]
            and prior.get("lane_head") == plan["head"] and prior.get("binding") == plan["binding"]
            and _ancestor(ctx.project, plan["head"], merge) and _ancestor(ctx.project, merge, tip)):
        return prior
    return {}


def _mark_landed(ctx: Context, ticket: str, session: str, plan: dict, tip: str, result: dict) -> None:
    detail = {"merge": result["merge"], "into": plan["into"], "tip_before": tip, "lane_head": plan["head"], "binding": plan["binding"],
              "already": bool(result.get("already")), "checks": len(result["evidence"]),
              "approved": bool(plan.get("approved")), "external": bool(plan.get("external")), "pr": plan.get("pr")}
    if not result.get("recorded"):
        runs.log_event(ctx, ticket, session, "landed", detail)
    runs.advance(ctx, ticket, "report", session, f"landed on {plan['into']}", None)
    runs.advance(ctx, ticket, "done", session, "landed", None)
    runs.release(ctx, ticket, session)
    land_approve.clear(ctx, ticket)


def _refuse_other_end(ctx: Context, record: dict, session: str, into: str) -> None:
    """Refuse a run that does not end in a local merge, and name the command that ends it (ending.py)."""
    if ending.step(ctx, record) == ending.LAND:
        return
    ticket, advice = record["ticket"], ending.advice(ctx, record, session)
    if land_approve.remote_only(ctx, ticket) and land_approve.has_remote(ctx):  # a local merge of the lane does not count either
        raise FactoryError("remote_required", f"run '{ticket}' is unattended, or autopilot has a marked session, "
                           f"so it lands only through a pull request: {advice}")
    if not unmerged.lands(ctx):
        why = ending.only_here(ctx) or "this project has no integration branch"
        raise FactoryError("no_integration_branch", f"{why}. The kernel merges nothing into '{into}', the branch the repository "
                           f"starts from: {advice}")
    raise FactoryError("not_a_lane", f"run '{ticket}' was not verified in a lane, and land merges only lanes: {advice}")


def land(ctx: Context, ticket: str, session: str, timeout: int | None = None, report: dict | None = None,
         *, expected: list[str] | None = None) -> dict:
    """Merge the lane, check the merged tree, and only then mark the run done."""
    ticket = runs._check_ticket(ticket)
    ignored = config.ignored_integration_branch(ctx)
    if ignored:
        raise FactoryError("integration_branch_ignored", (
            f"overrides.toml sets run.integration_branch = '{ignored}', but only the director's .factory/authority.toml "
            f"sets it, so land would merge into '{config.integration_branch(ctx)}' instead; park the run with the "
            "mismatch as its question"))
    unmerged.into(ctx)  # refused while the director's file cannot be read
    plan = _prepare(ctx, ticket, session)
    timeout = verify_run._timeout(ctx, timeout)
    external = plan["external"]
    remote_only = not external and land_approve.remote_only(ctx, ticket)
    if expected is not None:
        if external or remote_only:
            raise scope_error()
        plan["expected"] = expected
    elif report is not None:
        runs.log_event(ctx, ticket, session, "report", report)
    if remote_only:  # no remote here: the director merges the lane
        return _merge_ready(ctx, ticket, session, plan)
    plan.update(approved=land_approve.approved(ctx, ticket, plan["head"]), external=external)
    with file_lock(ctx.state / "cache" / LOCK):
        if external:  # nothing to merge, so no checkout to merge in
            recovered, tip = None, _out(ctx.project, "rev-parse", f"refs/heads/{plan['into']}")
            if not _ancestor(ctx.project, plan["head"], tip):
                raise FactoryError("unbound_verdict", "the integration tip no longer contains this head. Check the branch before retrying.")
            prior = _prior_landing(ctx, ticket, plan, tip)
            result = {"landed": True, "merge": prior.get("merge", tip), "already": True,
                      "recorded": bool(prior), "conflicts": [], "evidence": []}
            tip = prior.get("tip_before", tip)
        else:
            target = plan["target"] = integration_checkout(ctx, plan["into"])
            fair_base.recover(Context(project=target, plugin_root=ctx.plugin_root, home=ctx.state.parent))
            recovered = _recover(ctx, target)
            tip = _out(target, "rev-parse", "HEAD")
            if expected is not None:
                _require_pair(ctx, ticket, plan, tip)
                if report is not None:
                    runs.log_event(ctx, ticket, session, "report", report)
            with status_line.carried(target):  # the lane may bring one for the same ticket
                result = _attempt(ctx, ticket, session, plan, tip, timeout)
        if result["landed"]:
            _mark_landed(ctx, ticket, session, plan, tip, result)
    record = runs.load(ctx, ticket) or {}
    return {
        "next_step": _next_step(record.get("phase"), plan, ticket, session, result["evidence"]),
        "ticket": ticket, "session": session, "landed": result["landed"], "phase": record.get("phase"),
        "into": plan["into"], "merge": result.get("merge"), "tip_before": tip, "lane_head": plan["head"], "binding": plan["binding"],
        "conflicts": result["conflicts"], "question": record.get("question"), "recovered": recovered,
        "trailers": plan["trailers"], "evidence": result["evidence"],
    }


def _merge_ready(ctx: Context, ticket: str, session: str, plan: dict) -> dict:
    """A remote-only run in a project with no remote: record merge-ready, release, leave the run in integrate
    for the director's merge commit (land then records it as landed externally)."""
    runs.log_event(ctx, ticket, session, "merge_ready", {"into": plan["into"], "lane_head": plan["head"],
                                                         "binding": plan["binding"]})
    runs.release(ctx, ticket, session)
    return {
        "next_step": (f"merge-ready: unattended landing is remote-only and this project has no remote, so {ticket} "
                      f"waits in integrate for the director's merge commit; for a queue ticket run factory queue status {ticket} "
                      f"merge-ready --session {session}, then factory next"),
        "ticket": ticket, "session": session, "landed": False, "merge_ready": True, "phase": "integrate",
        "into": plan["into"], "merge": None, "tip_before": _out(ctx.project, "rev-parse", f"refs/heads/{plan['into']}"),
        "lane_head": plan["head"], "binding": plan["binding"], "conflicts": [], "question": None,
        "recovered": None, "trailers": plan["trailers"], "evidence": [],
    }


def _next_step(phase: str | None, plan: dict, ticket: str, session: str, evidence: list[dict]) -> str:
    if phase == "done":
        return "landed; run factory next"
    if phase == "build":
        if plan.get("expected"):
            return ("The proposed merge failed its checks. Preserve the reviewed commits. Verify any authorized repair "
                    "and request fresh approval for the revised pair before landing.")
        for entry in evidence:
            if entry["check"].startswith(principle_checks.PREFIX) and entry["result"] == "fail":
                rule = plan["binding"]["principles"][entry["check"].removeprefix(principle_checks.PREFIX)]
                repair = (f"In the lane run git merge {plan['into']} and reproduce with {entry['command']}"
                          if "command" in rule else "Correct the added lines in the lane, including any inherited change")
                return (f"The proposed merge into {plan['into']} failed {entry['check']} ({entry['detail']}). "
                        f"{repair}, commit the repair, then run factory verify {ticket} --session {session} and retry landing.")
        return (f"the merged tree failed: in the lane run git merge {plan['into']} so the failure shows there, "
                f"fix it, commit, then factory verify {ticket} --session {session}")
    return f"report the question from factory run show {ticket}, then run factory next"


def _handle(args: argparse.Namespace, ctx: Context) -> dict:
    expected = expectation(args)
    if args.approve:
        return land_approve.handle(args, ctx)
    if args.remote:
        return remote.land(ctx, args.ticket, args.session)
    return land(ctx, args.ticket, args.session, args.timeout, expected=expected)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `land ID --session S [--remote] [--timeout N]` and `land ID --approve`."""
    parser = sub.add_parser(
        "land", allow_abbrev=False,
        help="merge a verified lane into the integration branch, check the merged tree, then mark the run done",
    )
    parser.add_argument("ticket", help="ticket id")
    who = parser.add_mutually_exclusive_group(required=True)
    who.add_argument("--session", help="the claiming session id")
    who.add_argument("--approve", action="store_true",
                     help="the director's step: approve the merge of the lane head a run stopped at merge-ready "
                          "with; refused in an unattended session, without a terminal, and while autopilot is active")
    parser.add_argument("--remote", action="store_true",
                        help="land through a pull request: push the lane, open the pull request, merge it only "
                             "when factory/verify is green; the only way an unattended run merges")
    parser.add_argument("--timeout", type=int, help="seconds per feature test or principle command; default checks.timeout_seconds")
    merge_option(parser)
    parser.set_defaults(func=_handle)
