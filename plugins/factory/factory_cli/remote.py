"""Landing through the remote: push the lane, open a pull request, merge only on a green factory/verify.

`factory land ID --session S --remote` takes the same lane and the same bound verdict as a local
land (land.py), and the same authority: without the merge grant, unattended, it pushes the lane,
opens the pull request and stops at merge-ready. With it, it reads the required check
factory/verify on the pull request: pending waits in integrate, a failure anywhere sends the run
back to build as a failed verify would, and green merges with --match-head-commit at the bound
lane head. A lane that lacks the remote integration tip goes back to build without spending an
attempt: the gate checks the lane head, so the head must already hold what it merges into. A lane any of
whose commits adds or changes a secret file name, even one removed later, (secret_paths) is refused (secret_in_lane) before the push. Land never force-pushes and never passes --admin; a merge the server refuses is
reported as merge_blocked and the run stays in integrate.

`factory remote protect` is the director's step: it sets branch protection on the integration
branch that requires factory/verify from the GitHub Actions app (app id 15368), strict, applied to
administrators, with force pushes and deletion off. Setting protection replaces all of it, so a
branch already protected is refused (protection_exists) unless --replace is given. It is refused in an unattended process and
denied by the guard in a marked session. Which identities can still bypass the gate, and what the
scratch repository showed, is in ARCHITECTURE.md (Remote land gate).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

from factory_cli import authority, autopilot, claims, config, land_approve, pr_tend, project, runs, secret_paths
from factory_cli.common import Context, FactoryError

REMOTE = "origin"
CHECK = "factory/verify"
ACTIONS_APP_ID = 15368  # the GitHub Actions app; a status from any other identity does not satisfy the pin


def _gh(where: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["gh", *args], cwd=where, input=stdin, capture_output=True, text=True,
                              stdin=None if stdin is not None else subprocess.DEVNULL)
    except FileNotFoundError as exc:
        raise FactoryError("gh_missing", "gh (the GitHub CLI) is not installed or not on PATH") from exc


def _said(proc: subprocess.CompletedProcess) -> str:
    return (proc.stderr + proc.stdout).strip()


def _git(where: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True)


def _push(lane: Path, branch: str) -> None:
    """Push the lane's branch, never forced: a remote branch the lane does not contain is refused."""
    proc = _git(lane, "push", "-q", REMOTE, f"HEAD:refs/heads/{branch}")
    if proc.returncode != 0:
        raise FactoryError("push_refused", f"git push {REMOTE} {branch} was refused (land never forces a push): "
                           f"{_said(proc)}")


def _pull_request(lane: Path, ticket: str, plan: dict) -> int:
    """The open pull request from the run's branch into the integration branch, else the one merged at the
    lane head, else a new one: a pull request merged at an older head does not hold this head."""
    listed = _gh(lane, "pr", "list", "--head", plan["branch"], "--base", plan["into"], "--state", "all",
                 "--json", "number,state,headRefOid")
    try:
        found = json.loads(listed.stdout or "[]") if listed.returncode == 0 else []
    except json.JSONDecodeError:
        found = []
    for wanted in ("OPEN", "MERGED"):  # a closed one is not reused
        for entry in found:
            if not isinstance(entry, dict) or entry.get("state") != wanted:
                continue
            if wanted == "OPEN" or entry.get("headRefOid") == plan["head"]:  # merged at this head: landed
                return int(entry["number"])
    subject = _git(lane, "log", "-1", "--format=%s", plan["head"]).stdout.strip()
    made = _gh(lane, "pr", "create", "--base", plan["into"], "--head", plan["branch"],
               "--title", f"{ticket}: {subject}", "--body", "\n".join(plan["trailers"]))
    number = re.search(r"/pull/(\d+)", made.stdout)
    if made.returncode != 0 or not number:
        raise FactoryError("gh_failed", f"gh pr create failed: {_said(made)}")
    return int(number.group(1))


def check_state(lane: Path, pr: int) -> str:
    """pass, fail or pending for every factory/verify entry on the pull request; fail wins."""
    proc = _gh(lane, "pr", "checks", str(pr), "--json", "name,bucket")
    try:
        entries = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError:
        entries = []  # gh says "no checks reported" in plain text
    buckets = {entry.get("bucket") for entry in entries if isinstance(entry, dict) and entry.get("name") == CHECK}
    if buckets & {"fail", "cancel"}:
        return "fail"
    return "pass" if buckets == {"pass"} else "pending"


def _remote_tip(lane: Path, into: str) -> str | None:
    out = _git(lane, "ls-remote", REMOTE, f"refs/heads/{into}").stdout.split()
    return out[0] if out else None


def _held_remotely(lane: Path, head: str, into: str) -> bool:
    _git(lane, "fetch", "-q", REMOTE, into)
    return _git(lane, "merge-base", "--is-ancestor", head, "FETCH_HEAD").returncode == 0


def _contains(lane: Path, tip: str | None, head: str) -> bool:
    """The lane head holds the remote integration tip, so merging it changes nothing the gate did not check."""
    return tip is None or _git(lane, "merge-base", "--is-ancestor", tip, head).returncode == 0


def _merge(lane: Path, pr: int, head: str) -> str | None:
    merged = _gh(lane, "pr", "merge", str(pr), "--merge", "--match-head-commit", head)
    if merged.returncode != 0:
        raise FactoryError("merge_blocked", f"the server refused to merge pull request {pr}: {_said(merged)}; "
                           "land does not bypass branch protection, so the run stays in integrate")
    view = _gh(lane, "pr", "view", str(pr), "--json", "state,mergeCommit")
    try:
        return (json.loads(view.stdout).get("mergeCommit") or {}).get("oid")
    except (json.JSONDecodeError, AttributeError):
        return None


def _send_back(ctx: Context, plan: dict, ticket: str, session: str, seen: dict, tip: str | None) -> dict | None:
    """Back to build for a red check (an attempt), changes requested on the head or a lane behind the
    remote integration tip (no attempt), whatever the merge authority; None to go on."""
    lane, pr, into, verify = ctx.project, plan["pr"], plan["into"], f"factory verify {ticket} --session {session}"
    if check_state(lane, pr) == "fail":
        runs.land_failed(ctx, ticket, session, "fail", {"into": into, "pr": pr, "check": CHECK})
        phase = (runs.load(ctx, ticket) or {}).get("phase")
        return _result(plan, ticket, session, phase, check="fail", next_step=(
            f"{CHECK} failed on pull request {pr}: read its log with gh pr checks {pr}, fix the lane, commit, "
            f"then {verify}"))
    if pr_tend.review_on_head(seen):
        why, step = "review", (f"changes were requested on pull request {pr}: read them with gh pr view {pr} "
                               f"--comments, address them in the lane, commit, then {verify}")
    elif not _contains(lane, tip, plan["head"]):
        why, step = "behind", (f"{REMOTE}/{into} has commits the lane lacks, and the gate checks the lane head as "
                               f"it will merge: in the lane run git fetch {REMOTE} {into} and git merge "
                               f"{REMOTE}/{into}, resolve, commit, then {verify}")
    else:
        return None
    runs.advance(ctx, ticket, "build", session, f"pull request {pr}: {why}", None)
    return _result(plan, ticket, session, "build", check=why, next_step=step)


def _result(plan: dict, ticket: str, session: str, phase: str | None, **extra) -> dict:
    return {"ticket": ticket, "session": session, "phase": phase, "into": plan["into"], "lane_head": plan["head"],
            "binding": plan["binding"], "pr": plan["pr"], "remote": REMOTE, "landed": False, "merge_ready": False,
            "merge": None, "check": None, "trailers": plan["trailers"], **extra}


def _refuse_secrets(lane: Path, into: str, head: str) -> None:
    """Never push a lane any of whose commits adds or changes a secret file name (secret_paths), even
    one a later commit removed: the push carries every commit. --cc lists what a merge commit itself
    adds beyond its parents, so a secret slipped into a merge is seen, and a file one parent already had is not. Commits the local or the remote
    integration branch already holds are not the lane's, so an upstream key fixture blocks nothing."""
    bases = [f"^{into}"]
    if _git(lane, "fetch", "-q", REMOTE, into).returncode == 0:
        bases.append("^FETCH_HEAD")
    proc = subprocess.run(["git", "-C", str(lane), "log", "--format=", "--name-only", "--no-renames", "-z", "--cc",
                           "--diff-filter=AMR", head, *bases], capture_output=True, text=True, errors="replace")
    names = [name.strip("\n") for name in proc.stdout.split("\0")]  # -z: no quoting of unusual names
    hits = sorted(set(secret_paths.secrets_in([name for name in names if name])))
    if proc.returncode != 0 or hits:
        raise FactoryError("secret_in_lane", (
            f"the lane's commits carry secret files ({', '.join(hits[:5])}); remove them from the lane's history "
            "and gitignore them before landing" if hits else f"could not list the lane's changes: {proc.stderr.strip()}"))


def land(ctx: Context, ticket: str, session: str) -> dict:
    """Push, open the pull request, and merge it only on a green factory/verify with the authority to."""
    from factory_cli import land as local  # land imports this module for --remote
    ticket = runs._check_ticket(ticket)
    plan = local._prepare(ctx, ticket, session, local=False)
    lane, head, into = ctx.project, plan["head"], plan["into"]
    _refuse_secrets(lane, into, head)
    _push(lane, plan["branch"])
    plan["pr"] = _pull_request(lane, ticket, plan)
    if pr_tend.pr_of(runs.load(ctx, ticket) or {}) != plan["pr"]:
        runs.log_event(ctx, ticket, session, "pr_opened", {"pr": plan["pr"], "lane_head": head})
    tip = _remote_tip(lane, into)
    seen = pr_tend.view(lane, plan["pr"])
    merged = pr_tend.merged_oid(seen, head)  # merged at an older head lands nothing of this one
    held_here = land_approve.contained(ctx, head, into) and not land_approve.remote_only(ctx, ticket)
    external = bool(merged) or _held_remotely(lane, head, into) or held_here  # unattended: the server's word only
    if not external:
        back = _send_back(ctx, plan, ticket, session, seen, tip)
        if back:
            return back
    approved = land_approve.approved(ctx, ticket, head)
    allowed = authority.merge_allowed(ctx, claims.read_lock(runs.runs_dir(ctx), ticket), runs.load(ctx, ticket))
    if not (approved or external or allowed):
        runs.log_event(ctx, ticket, session, "merge_ready", {"into": into, "lane_head": head,
                                                             "binding": plan["binding"], "pr": plan["pr"]})
        runs.release(ctx, ticket, session)
        return _result(plan, ticket, session, "integrate", merge_ready=True, next_step=(
            f"merge-ready: authority.merge_integration is off, so pull request {plan['pr']} waits for the "
            f"director's merge; for a queue ticket run factory queue status {ticket} merge-ready "
            f"--session {session}, then factory next"))
    plan.update(approved=approved, external=external)
    state = "pass" if external else check_state(lane, plan["pr"])
    if state == "pending":
        return _result(plan, ticket, session, "integrate", check=state, next_step=(
            f"{CHECK} has not passed on pull request {plan['pr']} yet; when it finishes, run "
            f"factory land {ticket} --session {session} --remote again"))
    merge = merged or (tip if external else _merge(lane, plan["pr"], head))
    _held_remotely(lane, head, into)
    local._mark_landed(ctx, ticket, session, plan, tip or "", {"merge": merge, "evidence": [], "already": external})
    return _result(plan, ticket, session, "done", landed=True, merge=merge, check=state,
                   next_step="landed; run factory next")


def _protection(into: str) -> dict:
    return {"required_status_checks": {"strict": True, "checks": [{"context": CHECK, "app_id": ACTIONS_APP_ID}]},
            "enforce_admins": True, "required_pull_request_reviews": None, "restrictions": None,
            "allow_force_pushes": False, "allow_deletions": False}


def _existing(ctx: Context, into: str) -> bool:
    """Whether the branch is protected; a 404 (REST docs: get branch protection) means not. Any other
    failure refuses, so an unreadable answer never leads to an overwrite."""
    proc = _gh(ctx.project, "api", f"repos/{{owner}}/{{repo}}/branches/{into}/protection")
    if proc.returncode == 0:
        return True
    said = _said(proc)
    if "HTTP 404" in said:
        return False
    code = "protection_unavailable" if "Upgrade to GitHub Pro" in said else "gh_failed"
    raise FactoryError(code, f"reading the branch protection of {into} failed: {said}")


def protect(ctx: Context, branch: str | None, replace: bool = False) -> dict:
    """The director's step: require factory/verify from the Actions app on the integration branch."""
    if project.unattended(ctx):
        raise FactoryError("protect_refused", "an unattended session cannot change branch protection; the gate "
                           "is the director's, set from a shell that is not an autopilot session")
    autopilot.require_terminal("protect_refused", "remote protect")
    into = branch or config.integration_branch(ctx)
    existing = _existing(ctx, into)
    if existing and not replace:
        raise FactoryError("protection_exists", f"{into} already has branch protection, and setting it replaces all of "
                           "it (required reviews, other checks, restrictions); review it, then run factory remote "
                           "protect --replace")
    proc = _gh(ctx.project, "api", "-X", "PUT", f"repos/{{owner}}/{{repo}}/branches/{into}/protection",
               "--input", "-", stdin=json.dumps(_protection(into)))
    if proc.returncode != 0:
        said = _said(proc)
        code = "protection_unavailable" if "Upgrade to GitHub Pro" in said else "gh_failed"
        raise FactoryError(code, f"setting branch protection on {into} failed: {said}")
    return {"branch": into, "check": CHECK, "app_id": ACTIONS_APP_ID, "enforce_admins": True, "replaced": existing,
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
