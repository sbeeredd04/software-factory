"""Exporting leases to CSV.

Columns: id, unit_id, tenant_id, start_on, end_on (empty while open), rate (the rate in
effect on the export day), insurance_plan (empty for none), promo_code (empty for none).
"""
from __future__ import annotations

import csv
import io

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import leases_repo
from lockbay.services import rates

COLUMNS = ("id", "unit_id", "tenant_id", "start_on", "end_on", "rate", "insurance_plan", "promo_code")


def export(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)
    for lease in leases_repo.listing(conn):
        writer.writerow([lease["id"], lease["unit_id"], lease["tenant_id"], lease["start_on"], lease["end_on"] or "",
                         fmt(rates.rate_on(conn, lease, day)), lease["insurance_plan"] or "",
                         lease["promo_code"] or ""])
    return buffer.getvalue().splitlines()
