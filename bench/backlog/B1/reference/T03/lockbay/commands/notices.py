"""Commands for fee waivers, announcements, settings and the late fee, letter and feature
occupancy reports."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.reports import late_fee_report, letters_report, occupancy_by_feature
from lockbay.services import announcements, settings_admin, waivers


def _waive(conn, args):
    return waivers.waive(conn, args.invoice, args.reason, day_of(args.on))


def _waivers(conn, args):
    return waivers.listing(conn, args.month)


def _announce(conn, args):
    return announcements.announce(conn, args.subject, day_of(args.on))


def _fee_report(conn, args):
    return late_fee_report.report(conn, args.month)


def _letters_report(conn, args):
    return letters_report.report(conn, args.month)


def _setting(conn, args):
    return settings_admin.set_value(conn, args.key, args.value, day_of(args.on))


def _settings(conn, args):
    return settings_admin.listing(conn)


def _by_feature(conn, args):
    return occupancy_by_feature.report(conn)


def register(sub) -> None:
    p = command(sub, "setting", _setting, "change a facility setting: KEY VALUE")
    p.add_argument("key")
    p.add_argument("value")
    add_day(p)
    command(sub, "settings", _settings, "facility settings")
    command(sub, "occupancy-by-feature", _by_feature, "occupancy of units by feature")
    p = command(sub, "waive-fee", _waive, "take the late fee off an invoice")
    p.add_argument("invoice", type=int)
    p.add_argument("--reason", required=True)
    add_day(p)
    p = command(sub, "waivers", _waivers, "waived late fees")
    p.add_argument("--month")
    p = command(sub, "announce", _announce, "email every tenant with an open lease")
    p.add_argument("subject")
    add_day(p)
    p = command(sub, "late-fee-report", _fee_report, "late fees charged and waived in a month")
    p.add_argument("--month", required=True)
    p = command(sub, "letters-report", _letters_report, "collection letters of a month by kind")
    p.add_argument("--month", required=True)
