#!/usr/bin/env python3
"""Personal ledger CLI: entries kept in a JSON file named by LEDGER_FILE."""
import datetime
import json
import os
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

CENT = Decimal("0.01")
VALUE_OPTIONS = {"date"}


class LedgerError(Exception):
    """A user error: reported on stderr with exit status 1."""


def ledger_path() -> Path:
    return Path(os.environ.get("LEDGER_FILE", "ledger.json"))


def load_entries(path: Path) -> list[dict]:
    if not path.exists():
        return []
    text = path.read_text()
    if not text.strip():
        return []
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise LedgerError(f"corrupt ledger file {path}: {exc}") from None


def save_entries(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(entries, indent=2) + "\n")
    os.replace(tmp, path)


def parse_amount(text: str) -> Decimal:
    try:
        value = Decimal(text)
        if not value.is_finite() or value.quantize(CENT) != value:
            raise InvalidOperation
    except InvalidOperation:
        raise LedgerError(f"invalid amount: {text}") from None
    return value.quantize(CENT)


def parse_date(text: str) -> str:
    try:
        if len(text) != 10:
            raise ValueError
        datetime.datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        raise LedgerError(f"invalid date: {text}") from None
    return text


def fmt(value: Decimal) -> str:
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    if rounded == 0:
        rounded = Decimal("0.00")
    return format(rounded, "f")


def split_args(args: list[str]) -> tuple[list[str], dict]:
    positional, opts = [], {}
    i = 0
    while i < len(args):
        arg = args[i]
        if arg.startswith("--"):
            name = arg[2:]
            if name not in VALUE_OPTIONS or i + 1 >= len(args):
                raise LedgerError(f"unknown or incomplete option: {arg}")
            opts[name] = args[i + 1]
            i += 2
            continue
        positional.append(arg)
        i += 1
    return positional, opts


def find_index(entries: list[dict], text: str) -> int:
    try:
        wanted = int(text)
    except ValueError:
        raise LedgerError(f"invalid id: {text}") from None
    for index, entry in enumerate(entries):
        if entry["id"] == wanted:
            return index
    raise LedgerError(f"unknown id: {text}")


def cmd_add(pos: list[str], opts: dict) -> None:
    if len(pos) < 2:
        raise LedgerError("usage: add AMOUNT DESCRIPTION... [--date YYYY-MM-DD]")
    amount = parse_amount(pos[0])
    date = parse_date(opts["date"]) if "date" in opts else datetime.date.today().isoformat()
    path = ledger_path()
    entries = load_entries(path)
    new_id = max((e["id"] for e in entries), default=0) + 1
    entries.append({"id": new_id, "date": date, "amount": format(amount, "f"), "description": " ".join(pos[1:])})
    save_entries(path, entries)
    print(f"added {new_id}")


def cmd_delete(pos: list[str], opts: dict) -> None:
    if len(pos) != 1:
        raise LedgerError("usage: delete ID")
    path = ledger_path()
    entries = load_entries(path)
    removed = entries.pop(find_index(entries, pos[0]))
    save_entries(path, entries)
    print(f"deleted {removed['id']}")


def cmd_list(pos: list[str], opts: dict) -> None:
    entries = sorted(load_entries(ledger_path()), key=lambda e: (e["date"], e["id"]))
    for e in entries:
        print(f"{e['id']}\t{e['date']}\t{fmt(Decimal(e['amount']))}\t{e['description']}")


def cmd_balance(pos: list[str], opts: dict) -> None:
    total = sum((Decimal(e["amount"]) for e in load_entries(ledger_path())), Decimal(0))
    print(fmt(total))


COMMANDS = {"add": cmd_add, "delete": cmd_delete, "list": cmd_list, "balance": cmd_balance}


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in COMMANDS:
        print(f"usage: ledger.py {{{'|'.join(COMMANDS)}}} ...", file=sys.stderr)
        return 1
    try:
        pos, opts = split_args(argv[1:])
        COMMANDS[argv[0]](pos, opts)
    except LedgerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
