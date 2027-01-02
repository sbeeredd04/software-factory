"""Run records, claims and phases (ARCHITECTURE.md AD-8, R5, R12).

A run record lives at .factory/runs/<id>.json. Claims and the per-record write lock
live in claims.py. Only `run advance` and `run verdict` change the phase, and only
along TRANSITIONS; advance also checks the conditions the kernel can see (frozen
examples before plan, a scoped approval before a high-tier build).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
from collections.abc import Iterable, Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

from factory_cli import binding, claims, config, fuel, intent, plan_approval, project, tickets, trailers, untracked
from factory_cli.common import Context, FactoryError, above, folder, now, read_json, write_json

SCHEMA = 1
RUNS_DIR = "runs"
PHASES = (
    "ground", "intake", "plan", "build", "verify",
    "integrate", "report", "done", "parked", "closed",
)
TRANSITIONS: dict[str, tuple[str, ...]] = {
    "ground": ("intake", "plan"),
    "intake": ("plan", "parked"),
    "plan": ("build", "parked"),
    "build": ("verify", "parked"),
    "verify": ("integrate", "build", "parked"),
    "integrate": ("report", "ground", "build", "parked"),
    "report": ("done",),
    "parked": ("ground", "closed"),
    "done": (),
    "closed": (),
}
TIERS = ("low", "medium", "high")
VERDICTS = ("pass", "fail", "flaky", "environment", "mismatch")
_TICKET_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def _check_ticket(ticket: str) -> str:
    if not _TICKET_RE.match(ticket) or ".." in ticket:
        raise FactoryError("invalid_ticket", f"'{ticket}' is not a valid ticket id")
    return ticket


def runs_dir(ctx: Context) -> Path:
    return ctx.state / RUNS_DIR


def record_path(ctx: Context, ticket: str) -> Path:
    return runs_dir(ctx) / f"{_check_ticket(ticket)}.json"


def lock_path(ctx: Context, ticket: str) -> Path:
    return claims.lock_path(runs_dir(ctx), _check_ticket(ticket))


def load(ctx: Context, ticket: str) -> dict | None:
    """The run record, or None when no run exists (idle)."""
    path = record_path(ctx, ticket)
    if not path.is_file():
        return None
    return read_json(path)


def _retry_file(ctx: Context, ticket: str) -> Path:
    return runs_dir(ctx) / f"{_check_ticket(ticket)}.retry"


def _request_digest(ctx: Context, ticket: str, original: str | None = None, *, queue_state: dict | None = None) -> str | None:
    from factory_cli import queue

    # Queue validation allows local acceptance notes on an unchanged import.
    if queue_state is None:
        queue_state = queue._intake(ctx)
    entry = queue_state["items"].get(ticket, {})
    return entry.get("ticket_digest") if entry.get("imported") else queue._ticket_hash(ctx, ticket, original=original)


def pending_start(ctx: Context, ticket: str, *, queue_state: dict | None = None) -> dict | None:
    """Selection shares its intake read. A start or run creation checks the queue again."""
    path = _retry_file(ctx, ticket)
    if not path.is_file():
        return None
    note = read_json(path) if not path.is_symlink() else None
    if (not isinstance(note, dict) or note.get("schema") != 1 or note.get("ticket") != ticket
            or not isinstance(note.get("branch"), str) or not note["branch"].isprintable()
            or not isinstance(note.get("high"), bool)):
        raise FactoryError("corrupt_json", f"Review the local checkout record for {ticket}.")
    source = note.get("source")
    return note if source and source == _request_digest(ctx, ticket, source, queue_state=queue_state) else None


def remember_start(ctx: Context, ticket: str, branch: str, high: bool) -> bool:
    """Remember only an explicit local destination. Never copy the source, session, or grants."""
    with claims.record_lock(runs_dir(ctx), ticket):
        if load(ctx, ticket):
            return high
        prior = pending_start(ctx, ticket)
        source = prior["source"] if prior else _request_digest(ctx, ticket)
        if not source:
            return high
        high = high or bool(prior and prior["high"])
        note = {"schema": 1, "ticket": ticket, "source": source, "branch": branch, "high": high}
        if note != prior:
            write_json(_retry_file(ctx, ticket), note)
        return high


def retry_reason(note: dict) -> str:
    lane = " --lane high" if note["high"] else ""
    return (f"A previous start of {note['ticket']} stopped before checkout. Preserve its work and restrictions. "
            f"After review use --branch {shlex.quote(note['branch'])}{lane} with its current reviewed tip. "
            "For an authorized replacement, name the new branch and its full reviewed --base-sha.")


def _require(ctx: Context, ticket: str) -> dict:
    record = load(ctx, ticket)
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{ticket}'; run `factory run create` first")
    return record


@contextmanager
def _open_record(ctx: Context, ticket: str) -> Iterator[dict]:
    """Yield the record, read under its write lock; refuse before locking when absent."""
    _require(ctx, ticket)
    with claims.record_lock(runs_dir(ctx), ticket):
        yield _require(ctx, ticket)


def _require_host(ctx: Context) -> None:
    """Fail closed: an unattended process must name its Claude Code session, or no claim could tell it apart."""
    if not claims.host() and project.unattended(ctx):
        raise FactoryError("no_session", "an unattended run needs its Claude Code session id (CLAUDE_CODE_SESSION_ID) "
                           "to claim or change a run; none was found, so the command is refused")


def _check_session(ctx: Context, ticket: str, session: str, own: bool = False, *, live: bool = False) -> None:
    """Whether this session may write to the run: the one answer for every command (AD-8). A claim that ran out is renewed when it
    is the session's own, and taken over when it is another's; a live one of another session is refused. own: nothing is taken
    over, for the end of work that was begun under the claim. live: never renew or take over a claim."""
    _require_host(ctx)
    here = (str(ctx.project.resolve()), ctx.lane)
    lock = claims.read_lock(runs_dir(ctx), _check_ticket(ticket))
    if lock and claims.expired(lock):
        if live:
            raise FactoryError("claim_expired", f"run '{ticket}' needs a live claim before recording an observation")
        if not own or claims.usable(lock, session, *here):
            claim(ctx, ticket, session, _lease_minutes(ctx, None))
    claims.check_session(runs_dir(ctx), ticket, session, *here)


@contextmanager
def _held(ctx: Context, ticket: str, session: str, own: bool = False) -> Iterator[dict]:
    """The record under its write lock, for a session that may write to it: asked again there, since another session may have
    taken the run in between."""
    _require(ctx, ticket)
    _check_session(ctx, ticket, session, own)
    with _open_record(ctx, ticket) as record:
        claims.check_session(runs_dir(ctx), ticket, session, str(ctx.project.resolve()), ctx.lane)
        yield record


def _event(record: dict, event: str, detail: object = None) -> None:
    if event in {"assumption", "limits", "overturned", "verdict", "struck"}:
        # Older runs have already shown their current numbers. Keep that layout at the first new decision.
        record.setdefault("numbered_from", len(record["history"]))
    record["history"].append(
        {"at": now(), "phase": record["phase"], "event": event, "detail": detail},
    )


def _save(ctx: Context, record: dict) -> dict:
    write_json(record_path(ctx, record["ticket"]), record)
    return record


# ---- claims -----------------------------------------------------------------

IDLE = ("parked", "done", "closed")  # a claim on such a run does no work in its checkout


def resolve_base(ctx: Context, sha: str) -> str | None:
    """Compare abbreviated commit IDs without treating a branch or tag name as a pin."""
    from factory_cli import unmerged

    tip = unmerged._tip(ctx, sha.lower()) if unmerged._SHA.fullmatch(sha) else None
    return tip if tip and tip.startswith(sha.lower()) else None


def lane_step(ctx: Context, ticket: str, session: str, given: str = "", after: list[str] | None = None,
              requested: str | None = None, base_sha: str | None = None) -> str:
    """How ticket gets a checkout of its own: a new lane on the branch begin would pick (unmerged.begins), a sibling of
    the main checkout, never inside one. A branch that a checkout has already is worked there, by one session at a time.
    A new ask has no ticket on disk yet. Use its named prerequisites for both the lane and the retry."""
    from factory_cli import unmerged  # it imports this module

    home = above((ctx.home or ctx.project).resolve())[-1]
    if requested is not None or base_sha is not None:
        existing = load(ctx, ticket)
        found, start = requested or (existing and existing["branch"]), None
        if requested is not None:
            valid = unmerged._git(ctx, "check-ref-format", "--branch", requested)
            if (valid.returncode or valid.stdout != requested + "\n" or requested in unmerged._names(ctx)
                    or (existing and existing["branch"] != requested)):
                return "review the requested --branch before retrying begin"
            given += " --branch " + shlex.quote(requested)
        if base_sha is not None:
            tip = resolve_base(ctx, base_sha)
            if not tip:
                return "review the requested --base-sha before retrying begin"
            if existing:
                if tip != resolve_base(ctx, existing["base_sha"]):
                    return "review the recorded base before retrying begin with --base-sha"
            else:
                known_tip = unmerged.branch_tip(ctx, found or f"factory/{ticket}")
                if known_tip and not unmerged.holds(ctx, known_tip, tip):
                    return "review the branch and --base-sha together before retrying begin"
            given += " --base-sha " + base_sha
    else:
        found, start = unmerged.begins(ctx, ticket)
    branch = found or f"factory/{ticket}"
    begin = unmerged.begin_step(ctx, ticket, session, branch) + given
    if after:
        from factory_cli import next as selection

        begin += "".join(f" --after {dep}" for dep in after)
        done = selection._scan(ctx, None).done
        waiting = [dep for dep in after if dep not in done]
        if waiting:
            return f"wait for {', '.join(waiting)} to finish, then retry `{begin}`"
    if unmerged.elsewhere(ctx, branch):
        return f"run `{begin}`"
    if branch in unmerged._checkouts(ctx):
        if requested is not None:
            return f"wait until that session is done, then retry `{begin}`"
        return f"wait until that session is done: '{ticket}' is worked on branch {branch}, which is checked out here"
    place = home.parent / f"{home.name}.lanes" / ticket
    known = unmerged._tip(ctx, f"refs/heads/{branch}")
    # Let begin check the queue and refresh teammate work before it creates any local branch.
    cut = ([str(place), branch] if known and requested is None else
           ["--detach", str(place), start or unmerged.lane_start(ctx, ticket, after)])
    command = shlex.join(["git", "-C", str(home), "worktree", "add", *cut])
    return (f"work '{ticket}' in its own lane: run `{command} && cd {shlex.quote(str(place / folder(ctx.project)))}`, then "
            f"`{begin}` there")


def _require_checkout(ctx: Context, ticket: str, session: str, given: str, after: list[str] | None,
                      requested: str | None, base_sha: str | None) -> None:
    """Refuse a second Claude Code session in a checkout where another one's run is at work: both would
    switch the one HEAD and commit on each other's branches (live test i6)."""
    place = str(ctx.project.resolve())
    for other, lock in claims.occupants(runs_dir(ctx), ticket, place):
        if (load(ctx, other) or {}).get("phase") in IDLE:
            continue
        step = lane_step(ctx, ticket, session, given, after, requested, base_sha)
        raise FactoryError("checkout_in_use", (
            f"another Claude Code session holds run '{other}' in this checkout until {lock['lease_until']}; two "
            f"sessions in one checkout switch each other's branches, so {step}"))


@contextmanager
def checkout(ctx: Context, ticket: str, session: str, given: str = "", after: list[str] | None = None,
             requested: str | None = None, base_sha: str | None = None) -> Iterator[None]:
    """Hold this checkout's claim lock and refuse it while another session's run works here. given: the other options of the
    begin that asks, for the one the refusal names."""
    with claims.checkout_lock(runs_dir(ctx), str(ctx.project.resolve())):
        _require_checkout(ctx, ticket, session, given, after, requested, base_sha)
        yield


def claim(ctx: Context, ticket: str, session: str, minutes: int, *, reply_id: str | None = None) -> dict:
    """Claim, renew your own claim, or take over an expired one."""
    _require_host(ctx)
    from factory_cli import queue

    _require(ctx, ticket)  # before the locks: a refusal leaves no file behind
    queue.require_current(ctx, ticket)
    with checkout(ctx, ticket, session), _open_record(ctx, ticket) as record:
        if reply_id is not None:
            require_reply(ctx, record, reply_id)
        fuel.refuse_claim(ctx, record)
        event, detail, new = claims.take(runs_dir(ctx), ticket, session, minutes,
                                           claims.sticky(record, project.unattended(ctx)), str(ctx.project.resolve()),
                                           ctx.lane, portable=project.portable(ctx), tracked=record.get("claim"))
        record["claim"] = {key: value for key, value in new.items() if key != "worktree"}  # tracked: no paths
        _event(record, event, detail)
        _save(ctx, record)
    return {"claimed": True, "taken_over": event == "taken_over", "claim": new, "ticket": ticket}


def release(ctx: Context, ticket: str, session: str) -> dict:
    _require_host(ctx)
    with _open_record(ctx, ticket) as record:
        claims.check_session(runs_dir(ctx), ticket, session, str(ctx.project.resolve()), ctx.lane)
        lock_path(ctx, ticket).unlink(missing_ok=True)
        record["claim"] = None
        _event(record, "released", {"session": session})
        _save(ctx, record)
    return {"claimed": False, "taken_over": False, "ticket": ticket}


# ---- record changes ---------------------------------------------------------

def create(ctx: Context, ticket: str, branch: str, base_sha: str, max_attempts: int | None, *,
           retry: dict | None = None) -> dict:
    if max_attempts is None:
        max_attempts = int(config.load(ctx)["run"]["max_attempts"])
    from factory_cli import queue

    _check_budget(max_attempts)
    meta = queue.require_current(ctx, ticket)
    if not (tickets.ticket_dir(ctx, ticket) / tickets.TICKET_FILE).is_file():
        queue.require_unused(ctx, ticket)
    with claims.record_lock(runs_dir(ctx), ticket):
        if load(ctx, ticket) is not None:
            raise FactoryError("exists", f"a run for '{ticket}' already exists; use `factory run show {ticket}`")
        if pending_start(ctx, ticket) != retry:
            raise FactoryError("invalid_branch", f"Review the pending checkout with factory next --ticket {ticket} and use begin.")
        record = {
            "schema": SCHEMA, "ticket": ticket, "phase": "ground", "branch": branch,
            "base_sha": base_sha, "intent_version": intent.version(ctx), "tier": "low",
            "attempts": 0, "budget": {"max_attempts": max_attempts}, "question": None,
            "claim": None, "history": [],
        }
        # what differs from the base already is not the run's (continuation._untouched)
        found = trailers.patch_digest(ctx, base_sha, less=untracked.NOT_MADE)
        lay = untracked.tests(ctx.project)  # nor are the tests a person left there untracked (verify_judge._lay_there)
        _event(record, "created", {"branch": branch, "base_sha": base_sha, "found": found, **({"lay_there": lay} if lay else {})})
        if meta.get("review") == "high":
            _store_tier(record, "high", ["ticket requires plan review"])
        frozen = tickets.lock_id(ctx, ticket)
        if frozen:  # frozen before its run: the lock the run is judged by (binding.judged_by)
            _event(record, binding.FROZEN, {"lock": frozen})
        if retry and retry["high"]:
            _store_tier(record, "high", ["high review retained from the previous start"])
        _save(ctx, record)
        # A saved run takes precedence if cleanup is interrupted.
        if retry:
            with suppress(OSError):
                _retry_file(ctx, ticket).unlink(missing_ok=True)
        return record


def _check_budget(max_attempts: int) -> int:
    if max_attempts < 0:
        raise FactoryError("invalid_budget", "max attempts must be zero or more")
    return max_attempts


def _move(record: dict, target: str, event: str, detail: object, question: str | None) -> None:
    """Set the phase; parked needs a question, any other phase clears it."""
    if target == "parked":
        if not question or not question.strip():
            raise FactoryError("question_required", "moving to parked needs --question naming what the director must decide")
        record.pop("approved_plan", None)
        record["question"] = question.strip()
    else:
        record.pop("plan_request", None)
        record["question"] = None
    record["phase"] = target
    _event(record, event, detail)


def _detail(entry: dict) -> dict:
    detail = entry.get("detail")
    return detail if isinstance(detail, dict) else {}


def _job_detail(key: str, state: str, code: int | None) -> dict:
    if not isinstance(key, str) or not _TICKET_RE.fullmatch(key) or ".." in key:
        raise FactoryError("invalid_job", "--job needs a short id in the same format as a ticket id")
    valid = state == "started" and code is None
    if type(code) is int:
        valid = state == ("finished" if code == 0 else "failed")
    if not valid:
        raise FactoryError("invalid_job", "omit --exit-code for started, use 0 for finished or a nonzero integer for failed")
    return {"job": key, "state": state, "exit_code": code}


def _receipts(history: Iterable[dict]) -> Iterator[dict]:
    """Only return validated fields, even when reading a run from another checkout."""
    for entry in history:
        if isinstance(entry, dict) and entry.get("event") == "job":
            detail = _detail(entry)
            try:
                yield _job_detail(detail.get("job"), detail.get("state"), detail.get("exit_code"))
            except FactoryError:
                continue


def job_summary(record: dict) -> dict:
    """A reported start says nothing about whether the job is still running."""
    active, latest = set(), None
    earlier_failures = []
    for detail in _receipts(record.get("history") or []):
        if detail["state"] == "started":
            active.add(detail["job"])
        else:
            active.discard(detail["job"])
            if latest and latest["state"] == "failed":
                earlier_failures.append(latest)
            latest = detail
    summary = {"active": sorted(active), "latest": latest}
    if earlier_failures:
        summary["earlier_failures"] = earlier_failures
    return summary


def before_close(record: dict) -> str:
    """Job exits can only be recorded while the run is active."""
    if not job_summary(record)["active"]:
        return ""
    return ("check outstanding job results and record known exits while the run is open. "
            "Once the required results support delivery, ")


def job_note(record: dict) -> str:
    """Only validated job identifiers enter hook context. These observations confer no verdict."""
    summary = job_summary(record)
    active, last = summary["active"], summary["latest"]
    text = ""
    if active:
        more = f" and {len(active) - 3} more" if len(active) > 3 else ""
        text += (f" Started jobs {', '.join(active[:3])}{more}, current state unknown. "
                 "Check for a result before launching again.")
    if earlier := summary.get("earlier_failures"):
        more = f" and {len(earlier) - 3} more" if len(earlier) > 3 else ""
        failures = ", ".join(f"{job['job']} (exit {job['exit_code']})" for job in earlier[-3:])
        text += f" Earlier failures included {failures}{more}."
    if last:
        text += f" Last reported job {last['job']} {last['state']} (exit {last['exit_code']})."
    return text


def job(ctx: Context, ticket: str, session: str, key: str, state: str, exit_code: int | None) -> dict:
    """Report an external job once. A duplicate must not change the Stop hook's progress fingerprint."""
    detail = _job_detail(key, state, exit_code)
    try:
        return _record_job(ctx, ticket, session, detail)
    except FactoryError as refusal:
        if refusal.code not in ("not_claimed", "claim_expired"):
            raise
        # Diagnose a refused report after releasing the lock. A live owner can still settle a held job.
        from factory_cli import queue

        try:
            queue.require_current(ctx, ticket)
        except (FactoryError, OSError) as blocked:
            reason = "Could not confirm whether the queue allows a claim"
            if isinstance(blocked, FactoryError) and blocked.code in ("queue_hold", "queue_changed", "queue_blocked"):
                reason = "The queue blocks a new claim"
            raise FactoryError(refusal.code, f"Job {key} was not recorded. {reason} on {ticket}. "
                               f"Keep the evidence and inspect `factory next --ticket {ticket}` before retrying.") from None
        raise


def _record_job(ctx: Context, ticket: str, session: str, detail: dict) -> dict:
    key, state = detail["job"], detail["state"]
    with _open_record(ctx, ticket) as record:
        try:
            _check_session(ctx, ticket, session, live=True)
        except FactoryError as refusal:
            if record["phase"] in ("done", "closed") and refusal.code in ("not_claimed", "claim_expired"):
                raise FactoryError("idle_run", f"Run '{ticket}' is {record['phase']}. Job {key} was not recorded. "
                                   "Keep the evidence with the original job. A new claim cannot add it here.") from None
            raise
        if record["phase"] in IDLE:
            raise FactoryError("idle_run", f"cannot record a job while run '{ticket}' is {record['phase']}")
        previous = next((item for item in _receipts(reversed(record["history"])) if item["job"] == key), None)
        if previous == detail:
            return {"ticket": ticket, **detail, "recorded": False}
        if previous is None and state != "started":
            raise FactoryError("job_not_started", f"no start was recorded for job '{key}' on run '{ticket}'")
        if previous and previous["state"] != "started":
            raise FactoryError("job_ended", f"job '{key}' already ended on run '{ticket}', use a new id for a new job")
        _event(record, "job", detail)
        _save(ctx, record)
        return {"ticket": ticket, **detail, "recorded": True}


def approved(ctx: Context, record: dict) -> bool:
    return plan_approval.matches(ctx, record, record.get("approved_plan"))


def last_reply(record: dict) -> dict | None:
    """The last return from parked may lack a question. Never pair its answer with an earlier one."""
    for entry in reversed(record.get("history") or []):
        if entry.get("event") != "advanced" or entry.get("phase") != "ground":
            continue
        detail = _detail(entry)
        if detail.get("from") == "parked":
            question, answer = detail.get("question"), detail.get("answer")
            if isinstance(question, str) and question.strip() and isinstance(answer, str) and answer.strip():
                return {"question": question, "answer": answer}
            break
    return None


def answered_since_raise(record: dict) -> bool:
    """True when a parked run was answered (parked -> ground with an answer) after the
    latest tier event that raised the tier to high."""
    history = record.get("history") or []
    raised = max((i for i, e in enumerate(history) if e.get("event") == "tier"
                  and _detail(e).get("stored") == "high" and _detail(e).get("previous") != "high"),
                 default=-1)
    return any(e.get("event") == "advanced" and e.get("phase") == "ground"
               and _detail(e).get("from") == "parked" and _detail(e).get("answer")
               for e in history[raised + 1:])


def _last_pass(history: list) -> int:
    return max((i for i, e in enumerate(history)
                if e.get("event") == "verdict" and _detail(e).get("verdict") == "pass"), default=-1)


def lane_run(ctx: Context, record: dict) -> bool:
    """True when this call comes from a lane or the latest pass was verified in one (AD-4)."""
    history = record.get("history") or []
    last = _last_pass(history)
    return ctx.lane or (last >= 0 and bool(_detail(history[last]).get("lane")))


def landed(record: dict) -> bool:
    """True when a `landed` event (factory land) follows the latest pass verdict."""
    history = record.get("history") or []
    return any(e.get("event") == "landed" for e in history[_last_pass(history) + 1:])


def _frozen(ctx: Context, ticket: str) -> bool:
    try:
        return bool(tickets.verify(ctx, ticket)["ok"])
    except FactoryError:
        return False


def _check_gates(ctx: Context, record: dict, current: str, target: str, session: str, detail: str | None) -> None:
    """The AD-8 'When' conditions the kernel can check itself (AD-7, AD-10)."""
    from factory_cli import assume, ending  # they import this module

    ticket = record["ticket"]
    if current == "build" and target == "verify":
        tickets.require_no_draft(ctx, ticket)  # same run lock as the first submission
    if current == "intake" and target == "plan" and not _frozen(ctx, ticket):
        raise FactoryError("not_frozen", f"examples for '{ticket}' are not frozen or no longer match examples.lock; "
                           f"run `factory freeze {ticket}` and check `factory verify-lock {ticket}` before moving to plan")
    if current == "integrate" and target == "report":
        if not landed(record) or assume.unheld(record):
            assume.refuse_struck(ctx, record)
        if not landed(record):
            binding.require_plan(ctx, record)
            binding.require_rules(ctx, ticket, binding.latest(record) or {})
    if current == "integrate" and target == "report" and not landed(record) and ending.merges(ctx, record):
        raise FactoryError("not_landed", f"run '{ticket}' was verified in a lane, so it is done only once it has "
                           f"landed: run `{ending.command(ctx, record, session)}` in the lane")
    if target == "build":
        from factory_cli import queue

        if reason := queue.holds(ctx, ticket=ticket).get(ticket):
            raise FactoryError("queue_hold", f"{ticket}: {reason}. See factory queue show")
    if current == "plan" and target == "build" and record["tier"] == "high" and (
        not approved(ctx, record) or detail != record["approved_plan"]["plan"]
    ):
        raise FactoryError("approval_required", "use the exact approved plan as --detail. Otherwise park with "
                           "--question and --plan and resume with --approve-plan REQUEST_ID only after explicit approval.")


def _resume(record: dict, current: str, target: str, answer: str | None, max_attempts: int | None) -> dict:
    """Apply --answer and --max-attempts, which only parked -> ground accepts; return detail extras."""
    if answer is None and max_attempts is None:
        return {}
    if (current, target) != ("parked", "ground"):
        raise FactoryError("resume_only", "--answer and --max-attempts apply only when moving a parked run to ground")
    extra: dict = {}
    if answer is not None:
        if not answer.strip():
            raise FactoryError("invalid_answer", "--answer must state what the director decided")
        extra["answer"] = answer.strip()
        if not record.get("plan_request") and max_attempts is None and record.get("question"):
            extra["question"] = record["question"]
    if max_attempts is not None:
        extra["budget"] = {"max_attempts": _check_budget(max_attempts),
                           "previous": record["budget"]["max_attempts"], "attempts_before": record["attempts"]}
        record["budget"]["max_attempts"] = max_attempts
        record["attempts"] = 0
    return extra


def _refuse_unpark(ctx: Context, record: dict, session: str) -> None:
    if record["phase"] == "parked" and project.unattended(ctx):
        raise FactoryError("attended_only", f"only the director moves a run out of parked, in their own session: leave '{record['ticket']}' "
                           f"parked and run `factory next --session {session}`")


def advance(ctx: Context, ticket: str, target: str, session: str, detail: str | None,
            question: str | None, answer: str | None = None, max_attempts: int | None = None,
            *, plan: str | None = None, approve_plan: str | None = None, reply_id: str | None = None) -> dict:
    _refuse_unpark(ctx, _require(ctx, ticket), session)  # before the claim is taken over: the director's session needs it
    with _held(ctx, ticket, session) as record:
        _refuse_unpark(ctx, record, session)
        if reply_id is not None:
            require_reply(ctx, record, reply_id)
        current = record["phase"]
        allowed = TRANSITIONS.get(current, ())
        if target not in allowed:
            names = ", ".join(allowed) or "none"
            raise FactoryError("illegal_transition", f"cannot move run '{ticket}' from {current} to {target}; allowed: {names}")
        if current == "verify":
            raise FactoryError("verdict_required", f"leave verify with `factory run verdict {ticket}`, not advance")
        _check_gates(ctx, record, current, target, session, detail)
        extra = _resume(record, current, target, answer, max_attempts)
        if target == "verify":
            from factory_cli import assume
            extra.update(assume.verification_basis(ctx, record))
        if plan is not None:
            if target != "parked":
                raise FactoryError("invalid_plan_approval", "--plan applies only when parking for approval")
            record["plan_request"] = plan_approval.request(ctx, record, plan)
            extra["requested_plan"] = record["plan_request"]
        if approve_plan is not None:
            if (current, target) != ("parked", "ground") or extra:
                raise FactoryError("invalid_plan_approval", "--approve-plan alone records a parked plan decision")
            record["approved_plan"] = plan_approval.accept(ctx, record, approve_plan)
            extra.update(approved_plan=approve_plan, answer="Plan approved")
        _move(record, target, "advanced", {"from": current, "note": detail, **extra}, question)
        return _save(ctx, record)


def _read_evidence(path: str) -> list:
    try:
        evidence = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FactoryError("invalid_evidence", f"cannot read evidence file {path}: {exc}") from exc
    if not isinstance(evidence, list) or not all(isinstance(item, dict) for item in evidence):
        raise FactoryError("invalid_evidence", f"evidence file {path} must hold a JSON list of objects")
    return evidence


def latest_verification(record: dict) -> dict:
    """Last historical outcome, including a flaky rerun. Never fall back through an unreadable result."""
    for entry in reversed(record.get("history") or []):
        if entry.get("event") in ("verdict", "rerun"):
            verdict = _detail(entry).get("verdict")
            if entry["event"] == "rerun" and verdict != "flaky":
                return {}
            return entry if verdict in VERDICTS else {}
    return {}


def _apply_verdict(record: dict, outcome: str, detail: dict) -> None:
    """pass integrates, fail spends budget, flaky logs a rerun, others park."""
    if outcome == "flaky":
        _event(record, "rerun", detail)
    elif outcome == "pass":
        _move(record, "integrate", "verdict", detail, None)
    elif outcome == "fail":
        record["attempts"] += 1
        limit = record["budget"]["max_attempts"]
        if record["attempts"] <= limit:
            _move(record, "build", "verdict", detail, None)
        else:
            question = (f"Verify failed {record['attempts']} times and the budget of {limit} "
                        f"attempts is spent. Resume with a new attempt budget (run advance ground --answer ... --max-attempts N), rescope, or close the run?")
            _move(record, "parked", "verdict", detail, question)
    else:
        errors = [item for item in detail.get("evidence") or [] if item.get("result") == "error"]
        why = f" ({errors[0].get('check')}: {str(errors[0].get('detail'))[-240:]})" if errors else ""
        question = (f"Verify returned '{outcome}'{why}. Check the evidence in the run history, "
                    f"then answer to resume or close the run.")
        _move(record, "parked", "verdict", detail, question)


def _bound(ctx: Context, record: dict, outcome: str) -> dict | None:
    """The patch a verdict covers, and the lock it was judged by. A pass without the patch could never land or seal, so it
    is refused here."""
    try:
        return {**binding.bind(ctx.project, str(record["base_sha"])), "loose": untracked.split(ctx.project)[0],
                "lock": tickets.lock_id(ctx, record["ticket"])}
    except FactoryError as exc:
        if outcome == "pass":
            raise FactoryError("unbound_verdict", f"no pass is recorded for run '{record['ticket']}': the patch "
                               f"cannot be read ({exc.message})") from exc
        return None


def verdict(ctx: Context, ticket: str, session: str, outcome: str, evidence_file: str, *,
            rules: dict | None = None, inputs: dict | None = None, uncertain: list[str] | None = None) -> dict:
    """Record a verify result and apply the budget."""
    with _held(ctx, ticket, session, own=True) as record:
        if record["phase"] != "verify":
            raise FactoryError("illegal_transition", f"run '{ticket}' is in {record['phase']}, not verify")
        detail = {"verdict": outcome, "evidence": _read_evidence(evidence_file), "from": "verify",
                  "binding": _bound(ctx, record, outcome)}
        if rules is not None and inputs is not None:
            detail["kernel_checks"] = True
        if outcome == "pass":
            plan_approval.check_protected(ctx, record)
            if rules is None:  # A manual verdict has no kernel witness for a proven check.
                binding.require_rules(ctx, ticket, {})
                from factory_cli import feature_select
                inputs = binding.check_inputs(ctx, feature_select.changed_files(ctx.project, record["base_sha"]), ticket=ticket)
            elif rules:
                detail["binding"]["principles"] = rules
            binding.require_inputs(ctx, ticket, inputs)
            detail["binding"]["checks"] = inputs
            if uncertain and detail.get("kernel_checks"):
                detail["unconfirmed_change_tests"] = uncertain
        if ctx.lane:
            detail["lane"] = True
        _apply_verdict(record, outcome, detail)
        return _save(ctx, record)


def land_failed(ctx: Context, ticket: str, session: str, outcome: str, detail: dict) -> dict:
    """The merged tree failed its checks (factory land): leave integrate as a failed verify would."""
    with _held(ctx, ticket, session, own=True) as record:
        if record["phase"] != "integrate" or outcome == "pass":
            raise FactoryError("illegal_transition", f"run '{ticket}' is in {record['phase']}; a failed land leaves integrate")
        _apply_verdict(record, outcome, {"verdict": outcome, "from": "integrate", **detail})
        return _save(ctx, record)


def _check_tier(tier: str) -> str:
    if tier not in TIERS:
        raise FactoryError("invalid_tier", f"tier must be one of {', '.join(TIERS)}")
    return tier


def _store_tier(record: dict, tier: str, reasons: list) -> None:
    stored = record.get("tier", "low")
    new = max(stored, _check_tier(tier), key=TIERS.index)
    record["tier"] = new
    _event(record, "tier", {"computed": tier, "previous": stored, "stored": new, "reasons": list(reasons)})


def save_tier(ctx: Context, ticket: str, tier: str, reasons: list) -> dict:
    """Store max(stored, tier) and log a tier event. Never lowers."""
    with _open_record(ctx, ticket) as record:
        _store_tier(record, tier, reasons)
        return _save(ctx, record)


def raise_tier(ctx: Context, ticket: str, tier: str, session: str) -> dict:
    with _held(ctx, ticket, session) as record:
        if TIERS.index(_check_tier(tier)) < TIERS.index(record["tier"]):
            raise FactoryError("tier_lower", f"run '{ticket}' is tier {record['tier']}; a tier can be raised, never lowered")
        _store_tier(record, tier, ["raised by session"])
        return _save(ctx, record)


def log_event(ctx: Context, ticket: str, session: str, event: str, detail: object) -> dict:
    """Append one history event without changing the phase. The caller must hold the claim."""
    with _held(ctx, ticket, session) as record:
        from factory_cli import assume
        if event == assume.VERIFYING:
            detail = assume.verification_basis(ctx, record) or None
        _event(record, event, detail)
        return _save(ctx, record)


def note(ctx: Context, ticket: str, event: str, detail: object) -> dict:
    """Append one history event for the director, who holds no claim (factory strike)."""
    with _open_record(ctx, ticket) as record:
        _event(record, event, detail)
        return _save(ctx, record)


def list_runs(ctx: Context) -> list[dict]:
    folder = runs_dir(ctx)
    if not folder.is_dir():
        return []
    return [read_json(path) for path in sorted(folder.glob("*.json"))]


# ---- CLI --------------------------------------------------------------------

def _lease_minutes(ctx: Context, given: int | None) -> int:
    minutes = given if given is not None else int(config.load(ctx)["run"]["lease_minutes"])
    if minutes <= 0:
        raise FactoryError("invalid_lease", "lease minutes must be positive")
    return minutes


def _reply_id(ctx: Context, record: dict) -> str | None:
    """Bind a short reply to one ordinary build question, stable across claim changes."""
    if (record["phase"] != "parked" or not record.get("question") or record.get("tier") != "low"
            or record.get("plan_request") or record.get("approved_plan")
            or record["attempts"] > record["budget"]["max_attempts"]):
        return None
    history = record["history"]
    for i in reversed(range(len(history))):
        event = history[i]
        if event["event"] in ("claimed", "taken_over", "renewed", "released"):
            continue
        if event["event"] != "advanced" or event["phase"] != "parked" or _detail(event).get("from") != "build":
            return None
        from factory_cli import queue

        ticket = record["ticket"]
        content = queue._ticket_hash(ctx, ticket)
        if not content:
            return None
        decision = [ticket, record["branch"], record["base_sha"], history[0], i, event,
                    record["question"], content, tickets.lock_id(ctx, ticket)]
        return hashlib.sha256(json.dumps(decision, sort_keys=True).encode()).hexdigest()[:24]
    return None


def require_reply(ctx: Context, record: dict, reply_id: str) -> None:
    if project.unattended(ctx):
        raise FactoryError("attended_only", "Only the director in an attended session can answer.")
    if not reply_id or reply_id != _reply_id(ctx, record):
        raise FactoryError("invalid_reply", "Inspect the current decision privately with factory run show " + record["ticket"])


def _show(args: argparse.Namespace, ctx: Context) -> dict:
    others = getattr(args, "others", ())
    if getattr(args, "question", False):
        if others or args.check is not None:
            raise FactoryError("invalid_reply", "Use --question alone on one ticket.")
        record = _require(ctx, _check_ticket(args.ticket))
        lock = claims.read_lock(runs_dir(ctx), args.ticket)
        live = lock and not claims.expired(lock)
        return {**{k: record.get(k) for k in ("ticket", "branch", "phase", "question", "plan_request")},
                "claim": {k: lock.get(k) for k in ("session", "lease_until")} if live else None,
                "reply_id": _reply_id(ctx, record)}
    if not others:
        return _show_one(ctx, args.ticket, args.check)
    if args.check is None:
        raise FactoryError("invalid_check", "Give --check LABEL to compare several runs.")
    return {"runs": [_show_one(ctx, ticket, args.check) for ticket in (args.ticket, *others)]}


def unconfirmed_change_tests(detail: dict) -> list[str]:
    """Read only the saved pass. The files and the runner may have changed since then."""
    names = detail.get("unconfirmed_change_tests")
    if not names or not isinstance(names, list) or detail.get("kernel_checks") is not True or detail.get("verdict") != "pass":
        return []
    bound = detail.get("binding")
    checks = bound.get("checks") if isinstance(bound, dict) else None
    paths = checks.get("paths") if isinstance(checks, dict) else None
    if not isinstance(paths, list) or not all(isinstance(p, str) for p in paths):
        return []
    known = set(paths)
    for path in names:
        if (not isinstance(path, str) or path not in known or "\x00" in path
                or any(part in ("", ".", "..") for part in path.split("/"))):
            return []
    if len(set(names)) != len(names):
        return []
    for item in detail.get("evidence") or []:
        if not isinstance(item, dict) or item.get("check") != "change-test":
            continue
        command = item.get("command")
        if not isinstance(command, str) or not command.strip():
            continue
        if item.get("result") == "pass" or (item.get("result") == "skipped" and item.get("passed_both") is True):
            return names
    return []


_EXAMPLE_SKIPS = (("skipped", "example_skips"), ("base_skipped", "base_example_skips"))


def example_skips(ticket: str, evidence: list[dict]) -> dict:
    """Count the tests skipped within passing frozen commands, separately for each revision."""
    prefix = f".factory/tickets/{ticket}/{tickets.EXAMPLES}/"
    totals = {}
    for row in evidence:
        name = row.get("check")
        if not isinstance(name, str) or not name.startswith(prefix) or not row.get("command"):
            continue
        both = row.get("result") == "skipped" and row.get("passed_both") is True
        if not both and row.get("result") != "pass":
            continue
        for key, field in _EXAMPLE_SKIPS:
            count = row.get(key)
            if type(count) is int and count > 0 and (both or key == "skipped"):
                totals[field] = totals.get(field, 0) + count
    return totals


def unconfirmed_examples(ticket: str, detail: dict) -> list[str]:
    """Recover the frozen rows behind one saved comparison. Do not consult today's ticket or infer a gap from skips alone."""
    if detail.get("kernel_checks") is not True:
        return []
    evidence = detail.get("evidence") or []
    counts = [row.get("unconfirmed_examples") for row in evidence
              if row.get("check") == "same-behaviour" and row.get("result") == "skipped"]
    if len(counts) != 1 or type(counts[0]) is not int or counts[0] <= 0:
        return []
    prefix = f".factory/tickets/{ticket}/{tickets.EXAMPLES}/"
    paths = []
    for row in evidence:
        name = row.get("check")
        if (not isinstance(name, str) or not name.startswith(prefix) or row.get("result") != "skipped"
                or row.get("passed_both") or not row.get("command")):
            continue
        if not isinstance(row["command"], str) or not row["command"].strip() or not tickets.is_example(Path(name)):
            return []
        if not name.isprintable() or any(part in ("", ".", "..") for part in name[len(prefix):].split("/")):
            return []
        paths.append(name)
    return paths if len(paths) == len(set(paths)) == counts[0] else []


def _show_one(ctx: Context, ticket: str, check: str | None) -> dict:
    record = _require(ctx, _check_ticket(ticket))
    if check is None:
        return record
    if not check.strip():
        raise FactoryError("invalid_check", "Give the exact check label from the run.")
    if not isinstance(record, dict) or record.get("ticket") != ticket:
        raise FactoryError("corrupt_json", "The record does not match the requested ticket.")
    history = record.get("history")
    if not isinstance(history, list) or any(not isinstance(event, dict) for event in history):
        raise FactoryError("corrupt_json", "Invalid run history. Inspect the full run record.")
    created = history[0].get("at") if history and history[0].get("event") == "created" else None
    events = []
    for event in history:
        if event.get("event") not in ("verdict", "rerun"):
            continue
        detail = _detail(event)
        evidence = detail.get("evidence", [])
        if not isinstance(evidence, list) or any(not isinstance(row, dict) for row in evidence):
            raise FactoryError("corrupt_json", "Invalid check evidence. Inspect the full run record.")
        # An empty retest is relevant. A later pass on another check cannot establish recovery.
        results = []
        for row in evidence:
            if row.get("check") != check:
                continue
            result = {"command": row.get("command", ""), "result": row.get("result")}
            if detail.get("kernel_checks") is True and row.get("passed_both") is True and result["result"] == "skipped":
                result["passed_both"] = True
            if detail.get("kernel_checks") is True:
                counts = example_skips(ticket, [row])
                for key, field in _EXAMPLE_SKIPS:
                    if field in counts:
                        result[key] = counts[field]
            results.append(result)
        view = {"event": event["event"], "at": event.get("at"), "verdict": detail.get("verdict"), "results": results}
        if check == "same-behaviour" and detail.get("kernel_checks") is True and results:
            view.update(example_skips(ticket, evidence))
            if missing := unconfirmed_examples(ticket, detail):
                view["unconfirmed_examples"] = missing
        if check == "change-test" and (paths := unconfirmed_change_tests(detail)):
            view["unconfirmed_change_tests"] = paths
        events.append(view)
    return {"ticket": ticket, "created_at": created, "check": check, "events": events}


_HANDLERS = {
    "create": lambda a, c: create(c, _check_ticket(a.ticket), a.branch, a.base_sha, a.max_attempts),
    "claim": lambda a, c: claim(c, _check_ticket(a.ticket), a.session, _lease_minutes(c, a.lease_minutes)),
    "release": lambda a, c: release(c, _check_ticket(a.ticket), a.session),
    "job": lambda a, c: job(c, _check_ticket(a.ticket), a.session, a.job, a.state, a.exit_code),
    "advance": lambda a, c: advance(c, _check_ticket(a.ticket), a.phase, a.session, a.detail, a.question,
                                    a.answer, a.max_attempts, plan=a.plan, approve_plan=a.approve_plan),
    "verdict": lambda a, c: verdict(c, _check_ticket(a.ticket), a.session, a.verdict, a.evidence_file),
    "show": _show,
    "list": lambda a, c: {"runs": list_runs(c)},
    "raise-tier": lambda a, c: raise_tier(c, _check_ticket(a.ticket), a.tier, a.session),
}


def _dispatch(args: argparse.Namespace, ctx: Context) -> dict:
    return _HANDLERS[args.run_command](args, ctx)


def _add(run_sub: argparse._SubParsersAction, name: str, help_text: str,
         session: bool = True) -> argparse.ArgumentParser:
    parser = run_sub.add_parser(name, help=help_text)
    if name != "list":
        parser.add_argument("ticket", help="ticket id")
    if session:
        parser.add_argument("--session", required=True, help="the claiming session id")
    parser.set_defaults(func=_dispatch)
    return parser


def register(sub: argparse._SubParsersAction) -> None:
    """Add `run create|claim|release|job|advance|verdict|show|list|raise-tier`."""
    parser = sub.add_parser("run", help="run records, claims and phases")
    run_sub = parser.add_subparsers(dest="run_command", required=True)
    create_p = _add(run_sub, "create", "new run record in phase ground", session=False)
    create_p.add_argument("--branch", required=True)
    create_p.add_argument("--base-sha", required=True)
    create_p.add_argument("--max-attempts", type=int)
    claim_p = _add(run_sub, "claim", "claim a run for a session")
    claim_p.add_argument("--lease-minutes", type=int)
    _add(run_sub, "release", "release your claim")
    job_p = _add(run_sub, "job", "record an external job's reported start or result")
    job_p.add_argument("--job", required=True, help="unique job id within this run")
    job_p.add_argument("--state", required=True, choices=("started", "finished", "failed"))
    job_p.add_argument("--exit-code", type=int, help="omit for started, 0 for finished, nonzero for failed")
    adv = _add(run_sub, "advance", "checked phase transition")
    adv.add_argument("phase", choices=PHASES)
    adv.add_argument("--detail")
    adv.add_argument("--question")
    adv.add_argument("--plan", help="park a high-tier decision on this exact plan")
    adv.add_argument("--approve-plan", metavar="REQUEST_ID", help="explicit director approval of this pending plan only")
    adv.add_argument("--answer", help="parked -> ground only: what the director decided")
    adv.add_argument("--max-attempts", type=int, help="parked -> ground only: a new verify budget; resets attempts")
    ver = _add(run_sub, "verdict", "record a verify result and apply the budget")
    ver.add_argument("--verdict", required=True, choices=VERDICTS)
    ver.add_argument("--evidence-file", required=True)
    show = _add(run_sub, "show", "read a run or compare one check across selected runs", session=False)
    show.add_argument("others", nargs="*", metavar="ID", help="additional ticket ids for --check, in order")
    show.add_argument("--question", action="store_true", help="private decision and reference for a fast build reply")
    show.add_argument("--check", metavar="LABEL", help="show only this exact check's commands and results at each verdict and rerun")
    _add(run_sub, "list", "print every run record", session=False)
    tier_p = _add(run_sub, "raise-tier", "raise the stored tier; never lowers")
    tier_p.add_argument("tier", choices=TIERS)
