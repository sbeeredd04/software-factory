"""Operations commands: claims, tasks, nightly, rate-advice, legacy import, JSON dump/load."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.io import json_dump, legacy_import
from lockbay.services import claims, nightly, pricing, tasks


def _claim(conn, args):
    return claims.file_claim(conn, args.lease, args.amount, day_of(args.on))


def _claims(conn, args):
    return claims.listing(conn, args.lease)


def _task(conn, args):
    return tasks.add(conn, args.text, args.due, args.tenant, day_of(args.on))


def _done(conn, args):
    return tasks.finish(conn, args.task, day_of(args.on))


def _tasks(conn, args):
    return tasks.listing(conn, day_of(args.on))


def _nightly(conn, args):
    return nightly.run(conn, day_of(args.on))


def _advice(conn, args):
    return pricing.advise(conn)


def _legacy(conn, args):
    return legacy_import.run(conn, args.file, day_of(args.on))


def _dump(conn, args):
    return json_dump.dump(conn, args.file)


def _load(conn, args):
    return json_dump.load(conn, args.file)


def register(sub) -> None:
    p = command(sub, "claim", _claim, "file a protection plan claim: LEASE AMOUNT")
    p.add_argument("lease", type=int)
    p.add_argument("amount")
    add_day(p)
    p = command(sub, "claims", _claims, "claims of a lease")
    p.add_argument("lease", type=int)
    p = command(sub, "task", _task, "add a follow-up task")
    p.add_argument("text")
    p.add_argument("--due", required=True)
    p.add_argument("--tenant")
    add_day(p)
    p = command(sub, "done", _done, "mark a task done")
    p.add_argument("task", type=int)
    add_day(p)
    p = command(sub, "tasks", _tasks, "open tasks due by a day")
    add_day(p)
    p = command(sub, "nightly", _nightly, "the nightly run: billing on the 1st, late fees, letters")
    add_day(p)
    command(sub, "rate-advice", _advice, "street rate advice by size class")
    p = command(sub, "import-legacy", _legacy, "import accounts from the previous system")
    p.add_argument("file")
    add_day(p)
    p = command(sub, "dump", _dump, "write the whole database to a JSON file")
    p.add_argument("file")
    p = command(sub, "load", _load, "load a JSON dump into an empty database")
    p.add_argument("file")
