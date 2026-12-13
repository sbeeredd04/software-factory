"""Back-office commands: leads, overlock locks, reminders, vendor codes, journal, forecast,
merging tenants, letter text and housekeeping."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import (forecast, housekeeping, journal, leads, letter_text, merge, overlocks, reminders,
                              vendors)


def _lead(conn, args):
    return leads.add(conn, args.name, args.email, args.source, args.size, day_of(args.on), args.referrer)


def _convert(conn, args):
    return leads.convert(conn, args.lead, args.tenant, day_of(args.on))


def _lose(conn, args):
    return leads.lose(conn, args.lead, day_of(args.on))


def _leads(conn, args):
    return leads.listing(conn, args.open)


def _conversion(conn, args):
    return leads.conversion(conn, args.month)


def _add_lock(conn, args):
    return overlocks.add(conn, args.serial, day_of(args.on))


def _sweep(conn, args):
    return overlocks.sweep(conn, day_of(args.on))


def _locks(conn, args):
    return overlocks.listing(conn)


def _reminders(conn, args):
    return reminders.queue_due(conn, day_of(args.on))


def _outbox(conn, args):
    return reminders.outbox(conn, args.on)


def _vendor(conn, args):
    return vendors.add(conn, args.code, args.vendor, args.start, args.until, day_of(args.on))


def _vendors(conn, args):
    return vendors.listing(conn)


def _journal(conn, args):
    return journal.report(conn, args.month)


def _trial(conn, args):
    return journal.trial_balance(conn, args.month)


def _forecast(conn, args):
    return forecast.report(conn, args.month)


def _merge(conn, args):
    return merge.merge(conn, args.keep, args.drop, day_of(args.on))


def _letter(conn, args):
    return letter_text.render(conn, args.letter)


def _purge(conn, args):
    return housekeeping.purge_gate_log(conn, args.before, day_of(args.on))


def _search(conn, args):
    return housekeeping.search_audit(conn, args.text)


def register(sub) -> None:
    p = command(sub, "lead", _lead, "record a lead: NAME EMAIL SOURCE")
    p.add_argument("name")
    p.add_argument("email")
    p.add_argument("source")
    p.add_argument("--size")
    p.add_argument("--referrer")
    add_day(p)
    p = command(sub, "convert-lead", _convert, "turn a lead into a tenant: LEAD TENANT_ID")
    p.add_argument("lead", type=int)
    p.add_argument("tenant")
    add_day(p)
    p = command(sub, "lose-lead", _lose, "mark a lead lost")
    p.add_argument("lead", type=int)
    add_day(p)
    p = command(sub, "leads", _leads, "list leads")
    p.add_argument("--open", action="store_true")
    p = command(sub, "conversion", _conversion, "lead conversion for a month")
    p.add_argument("--month", required=True)
    p = command(sub, "add-lock", _add_lock, "add an overlock padlock")
    p.add_argument("serial")
    add_day(p)
    p = command(sub, "overlock-sweep", _sweep, "place and remove overlock padlocks")
    add_day(p)
    command(sub, "locks", _locks, "list overlock padlocks")
    p = command(sub, "reminders", _reminders, "queue due-soon reminders")
    add_day(p)
    p = command(sub, "outbox", _outbox, "queued emails")
    add_day(p, help_text="only this day")
    p = command(sub, "vendor-code", _vendor, "temporary gate code: CODE VENDOR --from DAY --until DAY")
    p.add_argument("code")
    p.add_argument("vendor")
    p.add_argument("--from", dest="start", required=True)
    p.add_argument("--until", required=True)
    add_day(p)
    command(sub, "vendor-codes", _vendors, "list vendor codes")
    p = command(sub, "journal", _journal, "journal entries of a month")
    p.add_argument("--month", required=True)
    p = command(sub, "trial-balance", _trial, "debits and credits by account for a month")
    p.add_argument("--month", required=True)
    p = command(sub, "forecast", _forecast, "what billing a month would charge")
    p.add_argument("--month", required=True)
    p = command(sub, "merge-tenants", _merge, "merge DROP into KEEP")
    p.add_argument("keep")
    p.add_argument("drop")
    add_day(p)
    p = command(sub, "letter", _letter, "print a collection letter")
    p.add_argument("letter", type=int)
    p = command(sub, "purge-gate-log", _purge, "delete old gate checks")
    p.add_argument("--before", required=True)
    add_day(p)
    p = command(sub, "audit-search", _search, "search the audit trail")
    p.add_argument("text")
