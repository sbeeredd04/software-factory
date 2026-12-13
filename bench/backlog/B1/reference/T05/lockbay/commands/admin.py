"""Admin commands: facility, set-facility, audit, doctor, version, backup."""
from __future__ import annotations

import shutil

from lockbay import __version__
from lockbay.commands.common import add_day, command, day_of
from lockbay.core.errors import BadInput
from lockbay.db import migrations
from lockbay.services import audit, doctor, facility


def _facility(conn, args):
    return facility.show(conn)


def _set_facility(conn, args):
    return facility.update(conn, args.name, args.phone, day_of(args.on))


def _audit(conn, args):
    if args.limit <= 0:
        raise BadInput("limit must be more than 0")
    return audit.latest(conn, args.limit) or ["no changes"]


def _doctor(conn, args):
    return doctor.run(conn)


def _version(conn, args):
    return [f"lockbay {__version__} (schema {migrations.version(conn)})"]


def _backup(conn, args):
    conn.commit()
    target = shutil.os.path.abspath(args.file)
    import sqlite3

    copy = sqlite3.connect(target)
    try:
        conn.backup(copy)
    finally:
        copy.close()
    return [f"backup written to {args.file}"]


def register(sub) -> None:
    command(sub, "facility", _facility, "show facility details")
    p = command(sub, "set-facility", _set_facility, "change facility details")
    p.add_argument("--name")
    p.add_argument("--phone")
    add_day(p)
    p = command(sub, "audit", _audit, "latest changes, newest first")
    p.add_argument("--limit", type=int, default=20)
    command(sub, "doctor", _doctor, "check the database for inconsistencies")
    command(sub, "version", _version, "program and schema version")
    p = command(sub, "backup", _backup, "copy the database to a file")
    p.add_argument("file")
