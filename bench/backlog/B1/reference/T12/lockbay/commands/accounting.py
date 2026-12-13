"""Commands for payment plans, deposits, unit features, inspections, contacts, quotes, receipts,
statements and the reports that go with them."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.io import payments_csv
from lockbay.reports import call_list, payments_report, rate_gap, retail_sales
from lockbay.services import (contacts, deposits, features, inspections, payment_plans, quotes, receipts,
                              statements)


def _plan(conn, args):
    return payment_plans.make(conn, args.tenant, args.installments, day_of(args.on))


def _plans(conn, args):
    return payment_plans.listing(conn, day_of(args.on))


def _plan_show(conn, args):
    return payment_plans.show(conn, args.plan, day_of(args.on))


def _deposit(conn, args):
    return deposits.make(conn, day_of(args.on))


def _deposits(conn, args):
    return deposits.listing(conn)


def _deposit_show(conn, args):
    return deposits.show(conn, args.deposit)


def _feature(conn, args):
    return features.add(conn, args.unit, args.feature, day_of(args.on))


def _unfeature(conn, args):
    return features.remove(conn, args.unit, args.feature, day_of(args.on))


def _find(conn, args):
    return features.find(conn, args.size, args.feature or [], args.climate)


def _inspect(conn, args):
    return inspections.inspect(conn, args.lease, args.result, args.note, day_of(args.on))


def _inspections(conn, args):
    return inspections.listing(conn, args.month)


def _uninspected(conn, args):
    return inspections.uninspected(conn)


def _contact(conn, args):
    return contacts.add(conn, args.tenant, args.name, args.phone, args.relation, day_of(args.on))


def _contacts(conn, args):
    return contacts.listing(conn, args.tenant)


def _remove_contact(conn, args):
    return contacts.remove(conn, args.contact, day_of(args.on))


def _quote(conn, args):
    return quotes.quote(conn, args.unit, day_of(args.on), args.plan, args.promo)


def _receipt(conn, args):
    return receipts.render(conn, args.payment)


def _statements(conn, args):
    return statements.send(conn, args.month, day_of(args.on))


def _rate_gap(conn, args):
    return rate_gap.report(conn)


def _payments_report(conn, args):
    return payments_report.report(conn, args.month)


def _call_list(conn, args):
    return call_list.report(conn, day_of(args.on))


def _retail_sales(conn, args):
    return retail_sales.report(conn, args.month)


def _export_payments(conn, args):
    return payments_csv.export(conn, args.month)


def register(sub) -> None:
    p = command(sub, "payment-plan", _plan, "put a tenant's open invoices on a payment plan")
    p.add_argument("tenant")
    p.add_argument("--installments", required=True)
    add_day(p)
    p = command(sub, "payment-plans", _plans, "payment plans and their status")
    add_day(p)
    p = command(sub, "payment-plan-show", _plan_show, "one payment plan")
    p.add_argument("plan", type=int)
    add_day(p)
    p = command(sub, "deposit", _deposit, "deposit cash and checks at the bank")
    add_day(p)
    command(sub, "deposits", _deposits, "list bank deposits")
    p = command(sub, "deposit-show", _deposit_show, "one bank deposit")
    p.add_argument("deposit", type=int)
    p = command(sub, "feature", _feature, "give a unit a feature")
    p.add_argument("unit")
    p.add_argument("feature")
    add_day(p)
    p = command(sub, "unfeature", _unfeature, "take a feature off a unit")
    p.add_argument("unit")
    p.add_argument("feature")
    add_day(p)
    p = command(sub, "find-units", _find, "available units with features")
    p.add_argument("--size")
    p.add_argument("--feature", action="append")
    p.add_argument("--climate", action="store_true")
    p = command(sub, "inspect", _inspect, "record a move-out inspection")
    p.add_argument("lease", type=int)
    p.add_argument("--result", required=True)
    p.add_argument("--note")
    add_day(p)
    p = command(sub, "inspections", _inspections, "move-out inspections")
    p.add_argument("--month")
    command(sub, "uninspected", _uninspected, "ended leases not yet inspected")
    p = command(sub, "alt-contact", _contact, "add an alternate contact: TENANT NAME PHONE RELATION")
    p.add_argument("tenant")
    p.add_argument("name")
    p.add_argument("phone")
    p.add_argument("relation")
    add_day(p)
    p = command(sub, "alt-contacts", _contacts, "a tenant's alternate contacts")
    p.add_argument("tenant")
    p = command(sub, "remove-alt-contact", _remove_contact, "remove an alternate contact")
    p.add_argument("contact", type=int)
    add_day(p)
    p = command(sub, "quote", _quote, "what a move-in would cost")
    p.add_argument("unit")
    p.add_argument("--plan")
    p.add_argument("--promo")
    add_day(p)
    p = command(sub, "receipt", _receipt, "print a payment receipt")
    p.add_argument("payment", type=int)
    p = command(sub, "send-statements", _statements, "queue monthly statements")
    p.add_argument("--month", required=True)
    add_day(p)
    command(sub, "rate-gap", _rate_gap, "leases below street rate")
    p = command(sub, "payments-report", _payments_report, "payments of a month by method")
    p.add_argument("--month", required=True)
    p = command(sub, "call-list", _call_list, "who to call about overdue rent")
    add_day(p)
    p = command(sub, "retail-sales", _retail_sales, "retail sales of a month by product")
    p.add_argument("--month", required=True)
    p = command(sub, "export-payments", _export_payments, "payments as CSV")
    p.add_argument("--month")
