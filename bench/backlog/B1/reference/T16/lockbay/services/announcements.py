"""Announcements to every tenant with an open lease (gate maintenance, office hours, ...).

`announce SUBJECT --on DAY` queues one email per tenant with a lease open on DAY, once per
tenant even with several units. The same subject on the same day is queued only once per tenant.
"""
from __future__ import annotations

import hashlib

from lockbay.core import dates, ids
from lockbay.db import leases_repo, outbox_repo, tenants_repo
from lockbay.services import audit


def announce(conn, subject: str, day_text: str) -> list[str]:
    text = ids.name(subject, "subject", 120)
    day = dates.parse_day(day_text).isoformat()
    digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:10]
    tenant_ids = sorted({lease["tenant_id"] for lease in leases_repo.active_on(conn, day)})
    queued = 0
    for tenant_id in tenant_ids:
        ref = f"announce:{day}:{digest}:{tenant_id}"
        if outbox_repo.queued(conn, ref):
            continue
        tenant = tenants_repo.get(conn, tenant_id)
        outbox_repo.queue(conn, day, tenant_id, tenant["email"], text, ref)
        queued += 1
    audit.record(conn, day, "announce", f"{queued} queued")
    noun = "email" if queued == 1 else "emails"
    return [f"queued {queued} {noun}"]
