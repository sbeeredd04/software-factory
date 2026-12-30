"""Landing through the remote: push the lane, open a pull request, merge only on a green factory/verify.

`factory land ID --session S --remote` takes the same lane and the same bound verdict as a local
land (land.py), and the same authority: without the merge grant, unattended, it pushes the lane,
opens the pull request and stops at merge-ready. With it, it reads the required check
factory/verify on the pull request: pending releases the claim and waits in integrate (ci_pending;
pr sync and next bring the run back when it finishes), a failure is rerun once on an unchanged head
(check_rerun) and then sends the run back to build as a failed verify would, and green merges with
--match-head-commit at the bound lane head. The run is landed only when the pull request then reads
MERGED or the head is on the remote branch; a merge the server only accepted (a merge queue) is
merge_queued and waits the same way. Blockers rank conflicts (behind), then review (changes requested or
an unresolved thread on the head), then CI. A lane that lacks the remote integration tip goes back to build without spending an
attempt: the gate checks the lane head, so the head must already hold what it merges into. A lane any of
whose commits adds or changes a secret file name, even one removed later, (secret_paths) is refused (secret_in_lane) before the push. Land never force-pushes and never passes --admin; a merge the server refuses is
reported as merge_blocked and the run stays in integrate.

`factory remote protect` is the director's step: it sets branch protection on the integration
branch that requires factory/verify from the GitHub Actions app (app id 15368), strict, applied to
administrators, with force pushes and deletion off. Setting protection replaces all of it, so a
branch already protected is refused (protection_exists) unless --replace is given; --replace keeps the
branch's other required checks beside factory/verify, but not its required reviews or restrictions. It is refused in an unattended process and
denied by the guard in a marked session. Which identities can still bypass the gate, and what the
scratch repository showed, is in ARCHITECTURE.md (Remote land gate).
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import signal
import subprocess
from pathlib import Path

from factory_cli import (
    assume, authority, autopilot, binding, claims, ending, findings, land_approve, pr_tend, project, runs, say, secret_paths, setup_commit,
    trailers, unmerged,
)
from factory_cli.common import Context, FactoryError, git_names

CHECK = "factory/verify"
ACTIONS_APP_ID = 15368  # the GitHub Actions app; a status from any other identity does not satisfy the pin
GH_TIMEOUT = 60.0  # seconds per gh call, so a hung gh cannot hold the waker lock; FACTORY_GH_TIMEOUT overrides


def _gh_timeout() -> float:
    try:
        value = float(os.environ.get("FACTORY_GH_TIMEOUT", GH_TIMEOUT))
    except ValueError:
        return GH_TIMEOUT
    return value if value > 0 else GH_TIMEOUT


def _gh(where: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    """Run gh with a timeout. gh runs in its own process group, so a timeout kills it and anything it started
    (a child that kept the pipes open would otherwise hold the call); the timeout raises gh_timeout."""
    argv, limit = ["gh", *args], _gh_timeout()
    try:
        proc = subprocess.Popen(argv, cwd=where, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                                start_new_session=True)
    except FileNotFoundError as exc:
        raise FactoryError("gh_missing", "gh (the GitHub CLI) is not installed or not on PATH") from exc
    try:
        out, err = proc.communicate(stdin, timeout=limit)
    except subprocess.TimeoutExpired as exc:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        raise FactoryError("gh_timeout", f"gh {' '.join(args[:2])} did not finish within {limit:g} s") from exc
    return subprocess.CompletedProcess(argv, proc.returncode, out, err)


def _said(proc: subprocess.CompletedProcess) -> str:
    return (proc.stderr + proc.stdout).strip()


def _git(where: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True)


def _name(ctx: Context) -> str:
    """The remote that finished work goes to (setup_commit.remote). Where nothing tells which, git says what is missing."""
    return setup_commit.remote(ctx) or "origin"


def _push(ctx: Context, branch: str) -> None:
    """Push the lane's branch, never forced: a remote branch the lane does not contain is refused."""
    proc = _git(ctx.project, "push", "-q", _name(ctx), f"HEAD:refs/heads/{branch}")
    if proc.returncode != 0:
        raise FactoryError("push_refused", f"git push {_name(ctx)} {branch} was refused (land never forces a push): "
                           f"{_said(proc)}")


def _listed(ctx: Context, branch: str, into: str) -> list[dict]:
    """The pull requests from branch into the integration branch, in any state."""
    listed = _gh(ctx.project, "pr", "list", "--head", branch, "--base", into, "--state", "all", "--json", "number,state,headRefOid")
    try:
        found = json.loads(listed.stdout or "[]") if listed.returncode == 0 else []
    except json.JSONDecodeError:
        found = []
    return [entry for entry in found if isinstance(entry, dict)] if isinstance(found, list) else []


def _merged_at(found: list[dict], heads: list[str]) -> tuple[int, str] | None:
    """(number, head) of the listed pull request that was merged at one of the heads: one merged at an older head does not
    hold the work that passed."""
    return next(((int(entry["number"]), entry["headRefOid"]) for entry in found
                 if entry.get("state") == "MERGED" and entry.get("headRefOid") in heads), None)


def _pull_request(ctx: Context, plan: dict, record: dict) -> int:
    """The pull request merged at the lane head, for which nothing is pushed, since the server may have deleted its branch;
    else the open one from the run's branch into the integration branch, else a new one, with the lane's branch pushed
    first. A new one says what the run decided alone and what was checked, and ends with the trailers. A closed one is not
    reused."""
    lane, found = ctx.project, _listed(ctx, plan["branch"], plan["into"])
    merged = _merged_at(found, [plan["head"]])
    if merged:
        return merged[0]
    push = authority.check(ctx, "push-feature")
    if not push["allowed"]:
        raise FactoryError("push_refused", f"Cannot push {plan['branch']}. {push['reason']}.")
    binding.require_plan(ctx, record)
    _push(ctx, plan["branch"])
    known = next((entry for entry in found if entry.get("state") == "OPEN"), None)
    if known:
        return int(known["number"])
    subject = _git(lane, "log", "-1", "--format=%s", plan["head"]).stdout.strip()
    body = say.body(ctx, record, plan["trailers"])
    binding.require_plan(ctx, record)
    made = _gh(lane, "pr", "create", "--base", plan["into"], "--head", plan["branch"],
               "--title", f"{record['ticket']}: {subject}",
               "--body", body)
    number = re.search(r"/pull/(\d+)", made.stdout)
    if made.returncode != 0 or not number:
        raise FactoryError("gh_failed", f"gh pr create failed: {_said(made)}")
    return int(number.group(1))


def _checks(lane: Path, pr: int) -> list[dict]:
    """The pull request's factory/verify entries (gh pr checks --json: name, bucket, link)."""
    proc = _gh(lane, "pr", "checks", str(pr), "--json", "name,bucket,link")
    try:
        entries = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError:
        entries = []  # gh says "no checks reported" in plain text
    return [e for e in entries if isinstance(e, dict) and e.get("name") == CHECK] if isinstance(entries, list) else []


def check_state(lane: Path, pr: int) -> str:
    """pass, fail or pending for every factory/verify entry on the pull request; fail wins."""
    return _check_state(_checks(lane, pr))


def _check_state(entries: list[dict]) -> str:
    buckets = {entry.get("bucket") for entry in entries}
    if buckets & {"fail", "cancel"}:
        return "fail"
    return "pass" if buckets == {"pass"} else "pending"


def _remote_tip(ctx: Context, into: str) -> str | None:
    out = _git(ctx.project, "ls-remote", _name(ctx), f"refs/heads/{into}").stdout.split()
    return out[0] if out else None


def _held_remotely(ctx: Context, head: str, into: str) -> bool:
    _git(ctx.project, "fetch", "-q", _name(ctx), into)
    return _git(ctx.project, "merge-base", "--is-ancestor", head, "FETCH_HEAD").returncode == 0


def _contains(lane: Path, tip: str | None, head: str) -> bool:
    """The lane head holds the remote integration tip, so merging it changes nothing the gate did not check."""
    return tip is None or _git(lane, "merge-base", "--is-ancestor", tip, head).returncode == 0


def _merge(lane: Path, pr: int, head: str) -> tuple[bool, str | None]:
    """Ask the server to merge, then read back whether it did: a merge queue only queues the pull request,
    so (merged, merge commit) comes from the pull request's state, never from the merge call's exit code."""
    merged = _gh(lane, "pr", "merge", str(pr), "--merge", "--match-head-commit", head)
    if merged.returncode != 0:
        raise FactoryError("merge_blocked", f"the server refused to merge pull request {pr}: {_said(merged)}; "
                           "land does not bypass branch protection, so the run stays in integrate")
    view = _gh(lane, "pr", "view", str(pr), "--json", "state,headRefOid,mergeCommit")
    try:
        oid = pr_tend.merged_oid(json.loads(view.stdout), head) if view.returncode == 0 else None
        return bool(oid), oid
    except (json.JSONDecodeError, AttributeError):
        return False, None


def _rerun(lane: Path, entries: list[dict]) -> bool:
    """Rerun the failed jobs of each red factory/verify workflow run; True when the server took one."""
    ids = {m.group(1) for e in entries if e.get("bucket") in ("fail", "cancel")
           for m in [re.search(r"/actions/runs/(\d+)", str(e.get("link") or ""))] if m}
    return any([_gh(lane, "run", "rerun", run_id, "--failed").returncode == 0 for run_id in sorted(ids)])


def _since_pass(ctx: Context, ticket: str, event: str, head: str) -> bool:
    from factory_cli.runs import _last_pass  # runs imports modules that import this one
    history = (runs.load(ctx, ticket) or {}).get("history") or []
    return any(e.get("event") == event and (e.get("detail") or {}).get("lane_head") == head
               for e in history[_last_pass(history) + 1:])


def _send_back(ctx: Context, plan: dict, ticket: str, session: str, seen: dict, tip: str | None) -> dict | None:
    """Conflicts, then review, then CI, as the blockers rank: back to build for a lane behind the remote
    integration tip or changes requested or an unresolved thread on the head (no attempt), or a red check
    (an attempt) after one rerun on the unchanged head; None to go on."""
    lane, pr, into, verify = ctx.project, plan["pr"], plan["into"], f"factory verify {ticket} --session {session}"
    if not _contains(lane, tip, plan["head"]):
        there = plan["remote"]
        why, step = "behind", (f"{there}/{into} has commits the lane lacks, and the gate checks the lane head as "
                               f"it will merge: in the lane run git fetch {there} {into} and git merge "
                               f"{there}/{into}, resolve, commit, then {verify}")
    else:
        review, threads = pr_tend.review_status(lane, pr, seen, plan["head"])
        if review == "pending":
            return _wait(ctx, plan, ticket, session, "ci_pending",
                         f"Pull request {pr} needs review or its details could not be confirmed for the verified head")
        if not review and not threads:
            checks = _checks(lane, pr)
            return _failed_check(ctx, plan, ticket, session, checks) if _check_state(checks) == "fail" else None
        why, step = "review", (f"changes were requested or a review thread is open on pull request {pr}: read "
                               f"them with gh pr view {pr} --comments, address them in the lane, commit, then {verify}")
    runs.advance(ctx, ticket, "build", session, f"pull request {pr}: {why}", None)
    return _result(plan, ticket, session, "build", check=why, next_step=step)


def _failed_check(ctx: Context, plan: dict, ticket: str, session: str, checks: list[dict]) -> dict:
    """Both the initial read and the last read before merging can find a failed check."""
    pr = plan["pr"]
    if not _since_pass(ctx, ticket, "check_rerun", plan["head"]) and _rerun(ctx.project, checks):
        return _wait(ctx, plan, ticket, session, "check_rerun", (
            f"{CHECK} failed on pull request {pr}; it was rerun once on the unchanged head, and the claim is "
            "released: factory pr sync sees the result, and factory next picks the run then"))
    runs.land_failed(ctx, ticket, session, "fail", {"into": plan["into"], "pr": pr, "check": CHECK})
    phase = (runs.load(ctx, ticket) or {}).get("phase")
    return _result(plan, ticket, session, phase, check="fail", next_step=(
        f"{CHECK} failed on pull request {pr}: read its log with gh pr checks {pr}, fix the lane, commit, "
        f"then factory verify {ticket} --session {session}"))


def _wait(ctx: Context, plan: dict, ticket: str, session: str, kind: str, why: str) -> dict:
    """Log that the pull request waits on the server (kind: ci_pending, check_rerun, merge_queued) and release
    the claim, so other work goes on; pr sync and next bring the run back when the server moves."""
    runs.log_event(ctx, ticket, session, kind, {"pr": plan["pr"], "lane_head": plan["head"]})
    runs.release(ctx, ticket, session)
    return _result(plan, ticket, session, "integrate", check="pending" if kind == "ci_pending" else kind, next_step=(
        f"{why}; to try it by hand, run factory run claim {ticket} --session {session}, then "
        f"factory land {ticket} --session {session} --remote"))


def _result(plan: dict, ticket: str, session: str, phase: str | None, **extra) -> dict:
    return {"ticket": ticket, "session": session, "phase": phase, "into": plan["into"], "lane_head": plan["head"],
            "binding": plan["binding"], "pr": plan["pr"], "remote": plan["remote"], "landed": False, "merge_ready": False,
            "merge": None, "check": None, "trailers": plan["trailers"], **extra}


def _refuse_secrets(ctx: Context, into: str, head: str) -> None:
    """Never push a lane any of whose commits adds or changes a secret file name (secret_paths), even
    one a later commit removed: the push carries every commit. --cc lists what a merge commit itself
    adds beyond its parents, so a secret slipped into a merge is seen, and a file one parent already had is not. Commits the local or the remote
    integration branch already holds are not the lane's, nor are those of the branch the repository starts from once the
    remote has them, so an upstream key fixture blocks nothing."""
    lane, there = ctx.project, _name(ctx)
    bases = [f"^{into}"] if unmerged._tip(ctx, f"refs/heads/{into}") else []
    if _git(lane, "fetch", "-q", there, into).returncode == 0:
        bases.append("^FETCH_HEAD")
    bases += [f"^{ref}" for ref in (f"refs/remotes/{there}/{name}" for name in unmerged._names(ctx)) if unmerged._tip(ctx, ref)]
    try:
        hits = sorted(set(secret_paths.secrets_in(git_names(
            lane, "log", "--format=", "--name-only", "--no-renames", "-z", "--cc", "--diff-filter=AMR", head, *bases))))
    except FactoryError as exc:
        raise FactoryError("secret_in_lane", f"could not list the lane's changes: {exc.message}") from exc
    if hits:
        raise FactoryError("secret_in_lane", f"the lane's commits carry secret files ({', '.join(hits[:5])}); remove them from "
                           "the lane's history and gitignore them before landing")


def _merged_already(ctx: Context, ticket: str, session: str, report: dict | None) -> dict | None:
    """The server's answer, asked before anything is asked of this checkout: the run's pull request was merged at a commit
    that seal or land had bound to the pass (unmerged.bound). Then the run is landed, from any branch or lane, with its
    branch here or gone, and nothing is pushed. None when the server says nothing of the kind."""
    from factory_cli import land as local  # land imports this module for --remote
    record = runs.load(ctx, ticket)
    heads = unmerged.bound(record) if record and record["phase"] == "integrate" and land_approve.has_remote(ctx) else []
    if not heads:
        return None
    runs._check_session(ctx, ticket, session)
    into = unmerged.into(ctx)[0]
    merged = _merged_at(_listed(ctx, str(record["branch"]), into), heads)
    if not merged:
        return None
    findings.refuse_open(record)
    assume.refuse_struck(record)
    history = record["history"]
    plan = {"into": into, "branch": record["branch"], "head": merged[1], "pr": merged[0], "remote": _name(ctx), "external": True,
            "binding": (history[runs._last_pass(history)].get("detail") or {}).get("binding"),
            "trailers": trailers.lines(ctx, record, merged[1])}
    tip = _remote_tip(ctx, into)
    merge = pr_tend.merged_oid(pr_tend.view(ctx.project, merged[0])) or tip
    if report is not None:
        runs.log_event(ctx, ticket, session, "report", report)
    local._mark_landed(ctx, ticket, session, plan, tip or "", {"merge": merge, "evidence": [], "already": True})
    return _result(plan, ticket, session, "done", landed=True, merge=merge, check="pass", next_step="landed; run factory next")


def land(ctx: Context, ticket: str, session: str, report: dict | None = None) -> dict:
    """Ask the server first (_merged_already); else push, open the pull request, and merge it only on a green factory/verify
    with the authority to. report: seal's, kept on the run once the patch at the lane head is known to be the one that
    passed, so that every commit the record names is one (unmerged.bound)."""
    from factory_cli import land as local  # land imports this module for --remote
    ticket = runs._check_ticket(ticket)
    done = _merged_already(ctx, ticket, session, report)
    if done:
        return done
    plan = local._prepare(ctx, ticket, session, merges=False) | {"remote": _name(ctx)}
    if report is not None:
        runs.log_event(ctx, ticket, session, "report", report)
    lane, head, into = ctx.project, plan["head"], plan["into"]
    _refuse_secrets(ctx, into, head)
    if not land_approve.has_remote(ctx):
        record = runs.load(ctx, ticket) or {}
        raise FactoryError("no_remote", f"this project has no remote to push to: {ending.advice(ctx, record, session)}")
    plan["pr"] = _pull_request(ctx, plan, runs.load(ctx, ticket) or {"ticket": ticket})
    if pr_tend.pr_of(runs.load(ctx, ticket) or {}) != plan["pr"]:
        runs.log_event(ctx, ticket, session, "pr_opened", {"pr": plan["pr"], "lane_head": head})
    tip = _remote_tip(ctx, into)
    seen = pr_tend.view(lane, plan["pr"])
    merged = pr_tend.merged_oid(seen, head)  # merged at an older head lands nothing of this one
    held_here = land_approve.contained(ctx, head, into) and not land_approve.remote_only(ctx, ticket)
    external = bool(merged) or _held_remotely(ctx, head, into) or held_here  # unattended: the server's word only
    if not external:
        back = _send_back(ctx, plan, ticket, session, seen, tip)
        if back:
            return back
    merges = unmerged.lands(ctx)  # into the branch the repository starts from, a person merges
    approved = merges and land_approve.approved(ctx, ticket, head)
    allowed = merges and authority.merge_allowed(ctx, claims.read_lock(runs.runs_dir(ctx), ticket), runs.load(ctx, ticket))
    if not (approved or external or allowed):
        runs.log_event(ctx, ticket, session, "merge_ready", {"into": into, "lane_head": head,
                                                             "binding": plan["binding"], "pr": plan["pr"]})
        runs.release(ctx, ticket, session)
        why = "authority.merge_integration is off" if merges else f"the kernel merges nothing into {into}, which is no integration branch"
        return _result(plan, ticket, session, "integrate", merge_ready=True, next_step=(
            f"merge-ready: {why}, so pull request {plan['pr']} waits for the "
            f"director's merge; for a queue ticket run factory queue status {ticket} merge-ready "
            f"--session {session}, then factory next"))
    plan.update(approved=approved, external=external)
    checks = [] if external else _checks(lane, plan["pr"])
    state = "pass" if external else _check_state(checks)
    if state == "fail":
        return _failed_check(ctx, plan, ticket, session, checks)
    if state != "pass":
        why = (f"{CHECK} has not finished on pull request {plan['pr']}" if checks else
               f"pull request {plan['pr']} has no {CHECK} check: the director adds the workflow on the default branch that "
               "reports it (docs/ARCHITECTURE.md, Remote land gate), and until then nothing lands")
        return _wait(ctx, plan, ticket, session, "ci_pending", (
            f"{why}; the claim is released: factory pr sync sees when it finishes, and factory next picks the run then"))
    merge = merged or tip
    if not external:
        binding.require_plan(ctx, runs._require(ctx, ticket))
        binding.require_rules(ctx, ticket, plan["binding"])
        done, oid = (False, None) if _since_pass(ctx, ticket, "merge_queued", head) else _merge(lane, plan["pr"], head)
        merge = oid or tip
        if not (done or _held_remotely(ctx, head, into)):  # landed only on MERGED or the head on the remote
            return _wait(ctx, plan, ticket, session, "merge_queued", (
                f"the server accepted the merge of pull request {plan['pr']} but has not merged it (a merge "
                "queue); factory pr sync sees when it merges, and factory next picks the run then"))
    local._mark_landed(ctx, ticket, session, plan, tip or "", {"merge": merge, "evidence": [], "already": external})
    return _result(plan, ticket, session, "done", landed=True, merge=merge, check=state,
                   next_step="landed; run factory next")


def _kept_checks(existing: dict | None) -> list[dict]:
    """The required checks the branch already has, other than factory/verify, as the PUT body takes them. The GET
    reports checks [{context, app_id}] and the older contexts list. An integer app_id is copied as is; a null one is
    left out of the entry, which per the REST docs (update branch protection) selects the app that recently provided the
    check, or any app if no GitHub App set it; never -1, which explicitly allows any app."""
    rsc = (existing or {}).get("required_status_checks") or {}
    found = [c for c in rsc.get("checks") or [] if isinstance(c, dict) and c.get("context")]
    found += [{"context": name} for name in rsc.get("contexts") or [] if isinstance(name, str)]
    kept: dict[str, dict] = {}
    for check in found:
        app = check.get("app_id")
        if check["context"] != CHECK and check["context"] not in kept:
            kept[check["context"]] = {"context": check["context"], **({"app_id": app} if isinstance(app, int) else {})}
    return list(kept.values())


def _protection(into: str, existing: dict | None = None) -> dict:
    checks = [{"context": CHECK, "app_id": ACTIONS_APP_ID}, *_kept_checks(existing)]
    return {"required_status_checks": {"strict": True, "checks": checks},
            "enforce_admins": True, "required_pull_request_reviews": None, "restrictions": None,
            "allow_force_pushes": False, "allow_deletions": False}


def _existing(ctx: Context, into: str) -> dict | None:
    """The branch's protection, or None when it has none; a 404 (REST docs: get branch protection) means none.
    Any other failure refuses, so an unreadable answer never leads to an overwrite."""
    proc = _gh(ctx.project, "api", f"repos/{{owner}}/{{repo}}/branches/{into}/protection")
    if proc.returncode == 0:
        try:
            data = json.loads(proc.stdout or "{}")
        except json.JSONDecodeError as error:
            raise FactoryError("gh_failed", f"reading the branch protection of {into} returned no JSON") from error
        return data if isinstance(data, dict) else {}
    said = _said(proc)
    if "HTTP 404" in said:
        return None
    code = "protection_unavailable" if "Upgrade to GitHub Pro" in said else "gh_failed"
    raise FactoryError(code, f"reading the branch protection of {into} failed: {said}")


def protect(ctx: Context, branch: str | None, replace: bool = False) -> dict:
    """The director's step: require factory/verify from the Actions app on the integration branch."""
    if project.unattended(ctx):
        raise FactoryError("protect_refused", "an unattended session cannot change branch protection; the gate "
                           "is the director's, set from a shell that is not an autopilot session")
    autopilot.require_terminal("protect_refused", "remote protect")
    into = branch or unmerged.into(ctx)[0]
    existing = _existing(ctx, into)
    if existing is not None and not replace:
        raise FactoryError("protection_exists", f"{into} already has branch protection, and setting it replaces all of "
                           "it (required reviews, restrictions; other required checks are kept); review it, then "
                           "run factory remote protect --replace")
    proc = _gh(ctx.project, "api", "-X", "PUT", f"repos/{{owner}}/{{repo}}/branches/{into}/protection",
               "--input", "-", stdin=json.dumps(_protection(into, existing)))
    if proc.returncode != 0:
        said = _said(proc)
        code = "protection_unavailable" if "Upgrade to GitHub Pro" in said else "gh_failed"
        raise FactoryError(code, f"setting branch protection on {into} failed: {said}")
    return {"branch": into, "check": CHECK, "app_id": ACTIONS_APP_ID, "enforce_admins": True, "replaced": existing is not None,
            "kept_checks": [c["context"] for c in _kept_checks(existing)],
            "hard_only_if": ["the agent's token has no admin on the repository",
                             "the agent's token cannot write workflow files (no workflow scope or permission)",
                             "the default branch, whose workflows run on pull_request_target, is protected too"]}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `remote protect [--branch B]`."""
    parser = sub.add_parser("remote", help="the server-side merge gate for landing through pull requests")
    inner = parser.add_subparsers(dest="remote_command", required=True)
    prot = inner.add_parser("protect", help="the director's step: require factory/verify from the GitHub Actions "
                            "app on the integration branch; refused in an unattended session")
    prot.add_argument("--branch", help="branch to protect; default run.integration_branch")
    prot.add_argument("--replace", action="store_true",
                      help="replace protection the branch already has; without it, existing protection is refused")
    prot.set_defaults(func=lambda args, ctx: protect(ctx, args.branch, args.replace))
