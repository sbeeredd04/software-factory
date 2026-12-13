"""Opening the database file.

A command opens the file once, brings its schema up to date (see migrations.py), does its work
and commits once at the end. When the command fails, nothing it wrote is kept.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from lockbay.db import migrations


def connect(path: str | Path) -> sqlite3.Connection:
    """Open (creating when missing) and migrate the database at path."""
    path = Path(path)
    if path.parent and not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    migrations.upgrade(conn)
    conn.commit()
    return conn


@contextmanager
def session(path: str | Path):
    """Yield a migrated connection; commit on success, roll back on any exception."""
    conn = connect(path)
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def one(conn: sqlite3.Connection, sql: str, params=()) -> sqlite3.Row | None:
    return conn.execute(sql, params).fetchone()


def all_rows(conn: sqlite3.Connection, sql: str, params=()) -> list[sqlite3.Row]:
    return conn.execute(sql, params).fetchall()


def scalar(conn: sqlite3.Connection, sql: str, params=(), default=None):
    row = conn.execute(sql, params).fetchone()
    if row is None or row[0] is None:
        return default
    return row[0]
