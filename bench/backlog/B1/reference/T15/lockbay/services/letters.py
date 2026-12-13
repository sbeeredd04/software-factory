"""Collection letters for overdue invoices.

`send-letters --on DAY` writes, for every invoice with a balance, each letter whose threshold
it has reached and that was not sent for that invoice before:

    late notice       10 or more days past due
    overlock notice   31 or more days past due
    lien notice       61 or more days past due

Letters are listed by tenant id, then invoice number, then threshold order.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.db import invoices_repo, ops_repo
from lockbay.services import audit, invoices, tenants

THRESHOLDS = (("late notice", 10), ("overlock notice", 31), ("lien notice", 61))


def due_letters(conn, day) -> list[tuple[str, int, str]]:
    out = []
    for row in invoices_repo.all_invoices(conn):
        if invoices.balance(conn, row) <= 0:
            continue
        late = dates.days_between(dates.from_iso(row["due_on"]), day)
        for kind, threshold in THRESHOLDS:
            if late >= threshold and not ops_repo.letter_exists(conn, row["id"], kind):
                out.append((row["tenant_id"], row["id"], kind))
    order = {kind: i for i, (kind, _) in enumerate(THRESHOLDS)}
    return sorted(out, key=lambda item: (item[0], item[1], order[item[2]]))


def send(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    letters = due_letters(conn, day)
    if not letters:
        return ["no letters"]
    out = []
    for tenant_id, invoice_id, kind in letters:
        ops_repo.letter_insert(conn, tenant_id, invoice_id, kind, day.isoformat())
        out.append(f"{tenant_id} | {kind} | invoice {invoice_id}")
    audit.record(conn, day.isoformat(), "letters", f"{len(letters)} sent")
    return out


def listing(conn, tenant_id: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    rows = ops_repo.letters_for(conn, tenant["id"])
    if not rows:
        return ["no letters"]
    return [f"{row['day']} | {row['kind']} | invoice {row['invoice_id']}" for row in rows]
