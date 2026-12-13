"""Gate activity per day between two days: checks, opened, denied, and the most frequent
denial reason of the day (ties: alphabetical; "-" when nothing was denied)."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import BadInput
from lockbay.db.connection import all_rows


def reason_of(result: str) -> str:
    return result.split(": ", 1)[1] if ": " in result else result


def report(conn, first_text: str, last_text: str) -> list[str]:
    first = dates.parse_day(first_text).isoformat()
    last = dates.parse_day(last_text).isoformat()
    if last < first:
        raise BadInput("--to is before --from")
    rows = all_rows(conn, "SELECT * FROM gate_log WHERE day BETWEEN ? AND ? ORDER BY day, id", (first, last))
    if not rows:
        return ["no gate activity"]
    days: dict[str, list] = {}
    for row in rows:
        days.setdefault(row["day"], []).append(row)
    lines = []
    for day, group in days.items():
        opened = [r for r in group if r["result"].startswith("open")]
        denied = [r for r in group if not r["result"].startswith("open")]
        reasons: dict[str, int] = {}
        for r in denied:
            reason = reason_of(r["result"])
            reasons[reason] = reasons.get(reason, 0) + 1
        top = min(reasons.items(), key=lambda item: (-item[1], item[0]))[0] if reasons else "-"
        lines.append(f"{day} | {len(group)} | {len(opened)} | {len(denied)} | {top}")
    return lines
