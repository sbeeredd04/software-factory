"""Printing every collection letter written on a day, for the mail run: each letter's text
(see letter_text.py) followed by a line of dashes, in letter order."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.db.connection import all_rows
from lockbay.services import letter_text

RULE = "-" * 40


def print_day(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    rows = all_rows(conn, "SELECT id FROM letters WHERE day = ? ORDER BY id", (day,))
    if not rows:
        return ["no letters"]
    lines = []
    for row in rows:
        lines += letter_text.render(conn, row["id"])
        lines.append(RULE)
    return lines
