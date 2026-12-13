"""The gate log as CSV: day, code, tenant_id (empty for unknown codes), result; between two days
inclusive, in the order the checks were made."""
from __future__ import annotations

import csv
import io

from lockbay.core import dates
from lockbay.core.errors import BadInput
from lockbay.db.connection import all_rows

COLUMNS = ("day", "code", "tenant_id", "result")


def export(conn, first_text: str, last_text: str) -> list[str]:
    first = dates.parse_day(first_text).isoformat()
    last = dates.parse_day(last_text).isoformat()
    if last < first:
        raise BadInput("--to is before --from")
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)
    for row in all_rows(conn, "SELECT * FROM gate_log WHERE day BETWEEN ? AND ? ORDER BY id", (first, last)):
        writer.writerow([row["day"], row["code"], row["tenant_id"] or "", row["result"]])
    return buffer.getvalue().splitlines()
