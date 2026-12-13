"""Units to and from CSV.

Export: id,size,dims,rate,climate,status, one row per unit by id (climate as yes or no).

Import:

The file has a header row: id,dims,rate,climate. climate is "yes" or "no". The import is all
or nothing: when any row is bad, or any id already exists or repeats in the file, nothing is
added and the error names the line (the header is line 1).
"""
from __future__ import annotations

import csv
import io
from pathlib import Path

from lockbay.core.errors import BadInput, LockbayError
from lockbay.services import units

HEADER = ["id", "dims", "rate", "climate"]


def read_rows(path: str) -> list[dict]:
    file = Path(path)
    if not file.exists():
        raise BadInput(f"no file {path}")
    with file.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != HEADER:
            raise BadInput(f"header must be {','.join(HEADER)}")
        return list(reader)


def parse_climate(text: str, line: int) -> bool:
    value = (text or "").strip().lower()
    if value not in ("yes", "no"):
        raise BadInput(f"line {line}: climate must be yes or no")
    return value == "yes"


def import_units(conn, path: str, day: str) -> list[str]:
    rows = read_rows(path)
    seen = set()
    for line, row in enumerate(rows, start=2):
        unit_id = (row["id"] or "").strip().upper()
        if unit_id in seen:
            raise BadInput(f"line {line}: unit {unit_id} repeats")
        seen.add(unit_id)
        climate = parse_climate(row["climate"], line)
        try:
            units.add(conn, row["id"], row["dims"], row["rate"], climate, day)
        except LockbayError as exc:
            raise type(exc)(f"line {line}: {exc.message}") from exc
    noun = "unit" if len(rows) == 1 else "units"
    return [f"imported {len(rows)} {noun}"]


def export(conn) -> list[str]:
    from lockbay.db import units_repo

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["id", "size", "dims", "rate", "climate", "status"])
    for row in units_repo.listing(conn):
        writer.writerow([row["id"], row["size"], f"{row['width_ft']}x{row['depth_ft']}",
                         f"{row['rate_cents'] // 100}.{row['rate_cents'] % 100:02d}",
                         "yes" if row["climate"] else "no", row["status"]])
    return buffer.getvalue().splitlines()
