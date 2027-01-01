"""`factory review`: what the fresh reviewers of one version proved, settled in one go (pending director sign-off).

What a review sees is decided by its text and hardly by chance: another reader with the same text saw 81% of the same faults again,
three with a part each twice as many as one (H105). So the reviewers of a version read it side by side, each its part, and the next
version gets one reviewer for what changed since (read).

They share the checkout with each other. So `finding add` runs a command on the change alone, and the old code takes the tree only
here, for a moment and for all findings at once, when the reviewers are done.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from factory_cli import binding, config, fair_base, findings, leftovers, proof, runs, unmerged
from factory_cli.common import Context, FactoryError, git_names
from factory_cli.verify_shell import run_shell

TIERS = ("medium", "high")  # whose changes get fresh reviewers
PARTS = ("ticket", "use", "before")  # what each of three goes through, as agents/reviewer.md words it
REVIEWED = "reviewed"  # the event with which a reviewer says that it has read the version


def _spoke(record: dict) -> list[tuple[str, str]]:
    """(the tree of the pass before it, the session) for each word of a reviewer."""
    tree, said = "", []
    for entry in record.get("history") or []:
        detail = entry.get("detail") if isinstance(entry.get("detail"), dict) else {}
        if entry.get("event") == "verdict" and detail.get("verdict") == "pass":
            tree = (detail.get("binding") or {}).get("tree", "")
        elif entry.get("event") in ("finding", REVIEWED):
            said.append((tree, detail.get("session", "")))
    return said


def _there(project: Path, tree: str) -> bool:
    """Whether git still has this tree. No commit holds it, so a clean-up of git takes it away some day."""
    return bool(tree) and subprocess.run(["git", "-C", str(project), "cat-file", "-e", f"{tree}^{{tree}}"], capture_output=True).returncode == 0


def read(ctx: Context, record: dict) -> str:
    """The latest version that a reviewer has read, as a tree of git. Empty when none has read any that git still has."""
    said = _spoke(record)
    return said[-1][0] if said and _there(ctx.project, said[-1][0]) else ""


def parts(ctx: Context, evidence: list[dict]) -> list[str]:
    """A part for each of the reviewers side by side; none when one goes through all of them, because the project asks for that or because
    its tests write over files of the checkout, where one reviewer's test would change what the other reads."""
    beside = (config.load(ctx).get("review") or {}).get("side_by_side", True) and not leftovers.written_over(evidence)
    return list(PARTS) if beside else []


def due(ctx: Context, record: dict) -> bool:
    """Whether the version of the latest pass still wants a reviewer: the tier asks for one, none has read it, and what changed since
    one read is more than documentation."""
    seen, now = read(ctx, record), (binding.latest(record) or {}).get("tree", "")
    return record.get("tier") in TIERS and (not seen or not _there(ctx.project, now) or not proof.only_documents(
        ctx.project, git_names(ctx.project, "diff", "--name-only", "--no-renames", "-z", seen, now)))


def told(ctx: Context, record: dict, evidence: list[dict]) -> tuple[str, str]:
    """What fresh reviewers have seen and what none has, for the report, from what the last verify made of their findings. Nothing of a
    tier that asks for none."""
    if record.get("tier") not in TIERS:
        return "", ""
    if not _spoke(record):
        return "", "the change by a fresh reviewer"
    reran = [one["result"] for one in evidence if one["check"].startswith(findings.PREFIX)]
    repaired = {0: "", 1: "one fault, now repaired"}.get(reran.count("pass"), f"{reran.count('pass')} faults, now repaired")
    proved = repaired or "no fault worth holding it up" * (not reran)
    return f"fresh reviewers proved {proved}" * bool(proved), "what changed since the last review" if due(ctx, record) else ""


def done(ctx: Context, ticket: str, session: str, *, tree: str | None = None) -> dict:
    """The reviewer has read the version that passed: said also when it proved nothing, so that nobody has to guess."""
    with runs._open_record(ctx, ticket) as record:
        findings.check_reviewer(record, session, tree)
        proven = sum(detail["session"] == session and detail["status"] == findings.PROVEN for _index, detail in findings.recorded(record))
        runs._event(record, REVIEWED, {"session": session, "proven": proven})
        runs._save(ctx, record)
    return {"ticket": ticket, "phase": record["phase"], "proven": proven}


def settle(ctx: Context, ticket: str, session: str, timeout: int | None) -> dict:
    """Ask the old code about each proven finding. What it does not share blocks, and the run goes back to build."""
    from factory_cli.verify_run import _Base, _timeout  # verify_run imports this module
    runs._require(ctx, runs._check_ticket(ticket))
    runs._check_session(ctx, ticket, session)
    limit = _timeout(ctx, timeout)
    with findings.in_turn(ctx):
        record = runs._require(ctx, ticket)
        if record["phase"] != "integrate":
            raise FactoryError("wrong_phase", f"run '{ticket}' is in {record['phase']}; a review is settled after verify passes (integrate)")
        now = (binding.latest(record) or {}).get("tree", "")
        readers = {who for tree, who in _spoke(record) if tree == now}
        if not readers:
            raise FactoryError("not_reviewed", f"no fresh reviewer has read this version of '{ticket}'; a factory:reviewer says so with factory finding done")
        newer = binding.newer(ctx.project, record)
        binding.check(ctx, record, less=newer)  # they left the tree as it passed
        waiting = findings.open_ones(record, findings.PROVEN, runs._last_pass(record["history"]))  # an earlier one passed with this version
        found: dict[str, list[int]] = {"blocking": [], "pre-existing": []}
        if waiting:
            base = _Base(ctx, ticket, unmerged.own_start(ctx, record))
            with leftovers.quietly(ctx, newer), base.window():
                for detail in waiting:
                    with findings.with_its_tests(ctx, ticket, detail) as replay:
                        out = run_shell(replay, ctx.project, limit, env=fair_base.base_env(ctx))
                    found[findings.on_old_code(detail, out)].append(detail["n"])
        with runs._held(ctx, ticket, session) as live:
            if found["blocking"]:
                runs._move(live, "build", findings.SETTLED, found, None)  # no attempt spent: the verdict was wrong
            else:
                runs._event(live, findings.SETTLED, found)
            live = runs._save(ctx, live)
    shown = [{key: detail[key] for key in ("n", "status", "claim", "command")} for _index, detail in findings.recorded(live)
             if detail["n"] in {one["n"] for one in waiting}]
    count = len(found["blocking"])
    step = (f"{count} proven fault{'s hold' if count != 1 else ' holds'} up the run: repair all of it, commit, then factory verify {ticket} --session {session}"
            if count else f"nothing holds up the run: go on with the rest that verify named, then factory seal {ticket} --session {session}")
    return {"ticket": ticket, "phase": live["phase"], "reviewers": len(readers), "findings": shown, "next_step": step}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `review ID --session S` (pending director sign-off)."""
    parser = sub.add_parser("review", help="settle what the fresh reviewers proved: what the old code does not share holds up the run")
    parser.add_argument("ticket", help="ticket id")
    parser.add_argument("--session", required=True, help="the claiming session id")
    parser.add_argument("--timeout", type=int, help="seconds for each command; default checks.timeout_seconds")
    parser.set_defaults(func=lambda args, ctx: settle(ctx, args.ticket, args.session, args.timeout))
