#!/usr/bin/env python3
"""Personal ledger CLI: entries kept in a JSON file named by LEDGER_FILE."""
import csv
import datetime
import json
import os
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation, getcontext
from pathlib import Path

CENT = Decimal("0.01")
getcontext().prec = 50
VALUE_OPTIONS = {"date", "category", "currency", "in", "from", "month"}
BASE = "USD"
DEFAULT_CATEGORY = "uncategorized"


class LedgerError(Exception):
    """A user error: reported on stderr with exit status 1."""


def ledger_path() -> Path:
    return Path(os.environ.get("LEDGER_FILE", "ledger.json"))


def load_entries(path: Path) -> list[dict]:
    """Read the JSON Lines ledger; a legacy JSON-array ledger is converted in place first."""
    if not path.exists():
        return []
    text = path.read_text()
    stripped = text.lstrip()
    try:
        if stripped.startswith("["):
            entries = json.loads(text)
            save_entries(path, entries)
            return entries
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    except json.JSONDecodeError as exc:
        raise LedgerError(f"corrupt ledger file {path}: {exc}") from None


def encode(entries: list[dict]) -> str:
    return "".join(json.dumps(e, separators=(",", ":")) + "\n" for e in entries)


def save_entries(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(encode(entries))
    os.replace(tmp, path)


def append_entries(path: Path, entries: list[dict]) -> None:
    """Append to a ledger already loaded (and so already in JSON Lines form)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as handle:
        handle.write(encode(entries))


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


def category_of(entry: dict) -> str:
    return entry.get("category", DEFAULT_CATEGORY)


def parse_category(text: str) -> str:
    name = text.strip().lower()
    if not name or any(ch.isspace() for ch in name):
        raise LedgerError(f"invalid category: {text!r}")
    return name


def currency_of(entry: dict) -> str:
    return entry.get("currency", BASE)


def parse_currency(text: str) -> str:
    code = text.strip().upper()
    if not code.isalpha():
        raise LedgerError(f"invalid currency: {text!r}")
    return code


class Rates:
    """Exchange rates from LEDGER_RATES: value of one unit in USD; loaded on first use."""

    def __init__(self) -> None:
        self._rates: dict[str, Decimal] | None = None

    def _load(self) -> dict[str, Decimal]:
        path = Path(os.environ.get("LEDGER_RATES", "rates.json"))
        rates: dict[str, Decimal] = {}
        if path.exists():
            try:
                raw = json.loads(path.read_text() or "{}")
                rates = {code.upper(): Decimal(str(value)) for code, value in raw.items()}
            except (json.JSONDecodeError, InvalidOperation, AttributeError) as exc:
                raise LedgerError(f"invalid rates file {path}: {exc}") from None
        rates[BASE] = Decimal(1)
        return rates

    def rate(self, code: str) -> Decimal:
        if self._rates is None:
            self._rates = self._load()
        if code not in self._rates or self._rates[code] <= 0:
            raise LedgerError(f"no exchange rate for {code}")
        return self._rates[code]

    def to_usd(self, entry: dict) -> Decimal:
        currency = currency_of(entry)
        amount = Decimal(entry["amount"])
        return amount if currency == BASE else amount * self.rate(currency)

    def from_usd(self, amount: Decimal, code: str) -> Decimal:
        return amount if code == BASE else amount / self.rate(code)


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
    category = parse_category(opts.get("category", DEFAULT_CATEGORY))
    currency = parse_currency(opts.get("currency", BASE))
    entry = {"id": new_id, "date": date, "amount": format(amount, "f"), "description": " ".join(pos[1:]),
             "category": category, "currency": currency}
    append_entries(path, [entry])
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
    if "category" in opts:
        wanted = parse_category(opts["category"])
        entries = [e for e in entries if category_of(e) == wanted]
    lines = []
    for e in entries:
        amount = fmt(Decimal(e["amount"]))
        if currency_of(e) != BASE:
            amount += f" {currency_of(e)}"
        lines.append(f"{e['id']}\t{e['date']}\t{amount}\t{e['description']}\n")
    sys.stdout.write("".join(lines))


def cmd_balance(pos: list[str], opts: dict) -> None:
    rates = Rates()
    target = parse_currency(opts.get("in", BASE))
    total = sum((rates.to_usd(e) for e in load_entries(ledger_path())), Decimal(0))
    print(fmt(rates.from_usd(total, target)))


def cmd_recategorize(pos: list[str], opts: dict) -> None:
    if len(pos) != 2:
        raise LedgerError("usage: recategorize ID CATEGORY")
    path = ledger_path()
    entries = load_entries(path)
    entry = entries[find_index(entries, pos[0])]
    entry["category"] = parse_category(pos[1])
    save_entries(path, entries)


def cmd_report(pos: list[str], opts: dict) -> None:
    rates = Rates()
    target = parse_currency(opts.get("in", BASE))
    totals: dict[str, Decimal] = {}
    for e in load_entries(ledger_path()):
        totals[category_of(e)] = totals.get(category_of(e), Decimal(0)) + rates.to_usd(e)
    for name in sorted(totals):
        print(f"{name}\t{fmt(rates.from_usd(totals[name], target))}")


def budgets_path() -> Path:
    return Path(os.environ.get("LEDGER_BUDGETS", "budgets.json"))


def load_budgets(path: Path) -> dict[str, list[dict]]:
    if not path.exists() or not path.read_text().strip():
        return {}
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise LedgerError(f"corrupt budgets file {path}: {exc}") from None


def parse_month(text: str) -> str:
    try:
        if len(text) != 7:
            raise ValueError
        datetime.datetime.strptime(text, "%Y-%m")
    except ValueError:
        raise LedgerError(f"invalid month: {text}") from None
    return text


def current_month() -> str:
    return datetime.date.today().isoformat()[:7]


def months_from(start: str, end: str):
    year, month = int(start[:4]), int(start[5:])
    while f"{year:04d}-{month:02d}" <= end:
        yield f"{year:04d}-{month:02d}"
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)


def budget_set(pos: list[str], opts: dict) -> None:
    if len(pos) != 2:
        raise LedgerError("usage: budget set CATEGORY AMOUNT [--from YYYY-MM]")
    category = parse_category(pos[0])
    amount = parse_amount(pos[1])
    if amount < 0:
        raise LedgerError(f"budget must not be negative: {pos[1]}")
    start = parse_month(opts.get("from", current_month()))
    path = budgets_path()
    budgets = load_budgets(path)
    plans = [p for p in budgets.get(category, []) if p["from"] != start]
    plans.append({"from": start, "amount": format(amount, "f")})
    budgets[category] = sorted(plans, key=lambda p: p["from"])
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(budgets, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, path)
    print(f"budget {category} {format(amount, 'f')} from {start}")


def budget_status(pos: list[str], opts: dict) -> None:
    if pos:
        raise LedgerError("usage: budget status [--month YYYY-MM]")
    month = parse_month(opts.get("month", current_month()))
    budgets = {cat: sorted(plans, key=lambda p: p["from"]) for cat, plans in load_budgets(budgets_path()).items() if plans}
    rates = Rates()
    spent: dict[tuple[str, str], Decimal] = {}
    for e in load_entries(ledger_path()):
        category = category_of(e)
        if category in budgets and e["date"][:7] <= month:
            key = (category, e["date"][:7])
            spent[key] = spent.get(key, Decimal(0)) - rates.to_usd(e)
    for category in sorted(budgets):
        plans = budgets[category]
        if plans[0]["from"] > month:
            continue
        carry = Decimal(0)
        for current in months_from(plans[0]["from"], month):
            amount = Decimal([p for p in plans if p["from"] <= current][-1]["amount"])
            available = amount + carry
            used = spent.get((category, current), Decimal(0))
            carry = available - used
        print(f"{category}\t{fmt(available)}\t{fmt(used)}\t{fmt(carry)}")


def cmd_budget(pos: list[str], opts: dict) -> None:
    actions = {"set": budget_set, "status": budget_status}
    if not pos or pos[0] not in actions:
        raise LedgerError("usage: budget {set|status} ...")
    actions[pos[0]](pos[1:], opts)


def dedupe_key(date: str, amount: Decimal, currency: str, description: str) -> tuple:
    return date, amount.quantize(CENT), currency, description


def parse_csv_row(number: int, row: dict) -> dict:
    try:
        date = datetime.datetime.strptime((row.get("Date") or "").strip(), "%m/%d/%Y").date().isoformat()
    except ValueError:
        raise LedgerError(f"row {number}: invalid date {row.get('Date')!r}") from None
    amount = parse_amount((row.get("Amount") or "").strip().replace(",", ""))
    currency = parse_currency((row.get("Currency") or "").strip() or BASE)
    description = (row.get("Description") or "").strip()
    return {"date": date, "amount": format(amount, "f"), "description": description,
            "category": DEFAULT_CATEGORY, "currency": currency}


def cmd_import(pos: list[str], opts: dict) -> None:
    if len(pos) != 1:
        raise LedgerError("usage: import FILE")
    source = Path(pos[0])
    try:
        with source.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            missing = {"Date", "Description", "Amount"} - set(reader.fieldnames or [])
            if missing:
                raise LedgerError(f"{source}: missing columns {', '.join(sorted(missing))}")
            rows = [parse_csv_row(number, row) for number, row in enumerate(reader, start=2)]
    except OSError as exc:
        raise LedgerError(f"cannot read {source}: {exc}") from None
    path = ledger_path()
    entries = load_entries(path)
    existing: dict[tuple, int] = {}
    for e in entries:
        key = dedupe_key(e["date"], Decimal(e["amount"]), currency_of(e), e["description"])
        existing[key] = existing.get(key, 0) + 1
    next_id = max((e["id"] for e in entries), default=0) + 1
    fresh, skipped = [], 0
    for row in rows:
        key = dedupe_key(row["date"], Decimal(row["amount"]), row["currency"], row["description"])
        if existing.get(key, 0) > 0:
            existing[key] -= 1
            skipped += 1
            continue
        fresh.append({"id": next_id, **row})
        next_id += 1
    append_entries(path, fresh)
    print(f"imported {len(fresh)}, skipped {skipped}")


COMMANDS = {"import": cmd_import, "budget": cmd_budget, "add": cmd_add, "delete": cmd_delete, "list": cmd_list, "balance": cmd_balance,
            "recategorize": cmd_recategorize, "report": cmd_report}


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
