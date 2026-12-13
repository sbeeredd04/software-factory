"""The clinicq command line: parse arguments, run one command, save on success."""
import argparse
import sys

from clinicq import billing, booking, cancel, checkin, closing, insurance, patients, queue, store, visits, walkin
from clinicq.errors import ClinicError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="clinicq")
    parser.add_argument("--db", default="clinic.json")
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add-patient")
    add.add_argument("patient")
    add.add_argument("name")
    sub.add_parser("patients")
    book = sub.add_parser("book")
    book.add_argument("patient")
    book.add_argument("day")
    book.add_argument("time")
    book.add_argument("--long", action="store_true")
    sub.add_parser("schedule").add_argument("day")
    check = sub.add_parser("checkin")
    check.add_argument("appointment")
    check.add_argument("time")
    check.add_argument("--triage", default="3")
    sub.add_parser("queue").add_argument("day")
    sub.add_parser("next").add_argument("day")
    sub.add_parser("balance").add_argument("patient")
    cancel_cmd = sub.add_parser("cancel")
    cancel_cmd.add_argument("appointment")
    cancel_cmd.add_argument("day")
    cancel_cmd.add_argument("time")
    sub.add_parser("close-day").add_argument("day")
    pay = sub.add_parser("pay")
    pay.add_argument("patient")
    pay.add_argument("amount")
    pay.add_argument("day")
    sub.add_parser("statement").add_argument("patient")
    plan = sub.add_parser("set-plan")
    plan.add_argument("patient")
    plan.add_argument("plan")
    sub.add_parser("claims").add_argument("day")
    walk = sub.add_parser("walkin")
    walk.add_argument("patient")
    walk.add_argument("day")
    walk.add_argument("time")
    walk.add_argument("--triage", default="3")
    return parser


COMMANDS = {
    "add-patient": (True, lambda d, a: patients.add_patient(d, a.patient, a.name)),
    "patients": (False, lambda d, a: patients.list_patients(d)),
    "book": (True, lambda d, a: booking.book(d, a.patient, a.day, a.time, a.long)),
    "schedule": (False, lambda d, a: booking.schedule(d, a.day)),
    "checkin": (True, lambda d, a: checkin.check_in(d, a.appointment, a.time, a.triage)),
    "queue": (False, lambda d, a: queue.show(d, a.day)),
    "next": (True, lambda d, a: visits.call_next(d, a.day)),
    "balance": (False, lambda d, a: billing.balance(d, a.patient)),
    "cancel": (True, lambda d, a: cancel.cancel(d, a.appointment, a.day, a.time)),
    "close-day": (True, lambda d, a: closing.close_day(d, a.day)),
    "pay": (True, lambda d, a: billing.pay(d, a.patient, a.amount, a.day)),
    "statement": (False, lambda d, a: billing.statement(d, a.patient)),
    "set-plan": (True, lambda d, a: insurance.set_plan(d, a.patient, a.plan)),
    "claims": (False, lambda d, a: insurance.claims(d, a.day)),
    "walkin": (True, lambda d, a: walkin.walk_in(d, a.patient, a.day, a.time, a.triage)),
}


def main(argv: list[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    writes, handler = COMMANDS[args.command]
    try:
        data = store.load(args.db)
        output = handler(data, args)
    except ClinicError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return exc.code
    if writes:
        store.save(args.db, data)
    print(output)
    return 0
