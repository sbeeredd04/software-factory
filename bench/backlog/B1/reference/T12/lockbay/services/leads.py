"""Leads: people who asked about a unit.

A lead has a name, an email, a source (walk-in, phone, web or referral) and optionally the
size class they want. A referral lead may name the tenant who referred them; that tenant earns a
credit when the lead is converted (see referrals.py). A lead is open until it is converted into a tenant or marked lost. The
conversion report counts, for leads added in a month, how many were converted, by source.
"""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.core.errors import BadInput, NotFound, Refused
from lockbay.db import leads_repo
from lockbay.reports.occupancy import percent
from lockbay.services import audit, referrals, sizes, tenants

SOURCES = ("walk-in", "phone", "web", "referral")


def parse_source(text: str) -> str:
    value = (text or "").strip().lower()
    if value not in SOURCES:
        raise BadInput(f"bad source: {text!r}")
    return value


def get(conn, lead_id: int):
    row = leads_repo.get(conn, lead_id)
    if row is None:
        raise NotFound(f"no lead {lead_id}")
    return row


def add(conn, name: str, email: str, source: str, size: str | None, day_text: str,
        referrer: str | None = None) -> list[str]:
    who = ids.name(name)
    mail = ids.email(email)
    src = parse_source(source)
    want = sizes.parse_class(size) if size else None
    day = dates.parse_day(day_text).isoformat()
    referrer_id = None
    if referrer is not None:
        if src != "referral":
            raise BadInput("only a referral lead has a referrer")
        referrer_id = tenants.get(conn, referrer)["id"]
    lead_id = leads_repo.insert(conn, who, mail, src, want, day, referrer_id)
    audit.record(conn, day, "lead", f"#{lead_id} {src}")
    return [f"lead {lead_id} added"]


def convert(conn, lead_id: int, tenant_id: str, day_text: str) -> list[str]:
    """Turn the lead into a tenant with the given id, using the lead's name and email."""
    lead = get(conn, lead_id)
    if lead["status"] != "open":
        raise Refused(f"lead {lead_id} is {lead['status']}")
    day = dates.parse_day(day_text).isoformat()
    lines = tenants.add(conn, tenant_id, lead["name"], lead["email"], None, day)
    new_id = ids.tenant_id(tenant_id)
    leads_repo.close(conn, lead_id, "converted", day, new_id)
    if lead["referrer_id"] and lead["referrer_id"] != new_id:
        lines += referrals.reward(conn, lead["referrer_id"], new_id, day)
    return [f"lead {lead_id} converted"] + lines


def lose(conn, lead_id: int, day_text: str) -> list[str]:
    lead = get(conn, lead_id)
    if lead["status"] != "open":
        raise Refused(f"lead {lead_id} is {lead['status']}")
    day = dates.parse_day(day_text).isoformat()
    leads_repo.close(conn, lead_id, "lost", day, None)
    audit.record(conn, day, "lead-lost", f"#{lead_id}")
    return [f"lead {lead_id} lost"]


def listing(conn, open_only: bool) -> list[str]:
    rows = leads_repo.listing(conn, "open" if open_only else None)
    if not rows:
        return ["no leads"]
    return [f"{row['id']} | {row['name']} | {row['source']} | {row['size'] or '-'} | {row['added_on']} | {row['status']}"
            for row in rows]


def conversion(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    first = dates.first_of(year, mon)
    rows = leads_repo.between(conn, first.isoformat(), dates.last_of_month(first).isoformat())
    if not rows:
        return ["no leads"]
    lines, total, won = [], 0, 0
    for source in SOURCES:
        group = [r for r in rows if r["source"] == source]
        if not group:
            continue
        converted = sum(1 for r in group if r["status"] == "converted")
        total += len(group)
        won += converted
        lines.append(f"{source} | {converted} of {len(group)} | {percent(converted, len(group))}%")
    lines.append(f"all | {won} of {total} | {percent(won, total)}%")
    return lines
