#!/usr/bin/env python3
"""Personal ledger: entries, categories, currencies, budgets and bank CSV import."""
import argparse
import csv
import datetime
import json
import os
import sys
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
LEDGER = os.environ.get("LEDGER_FILE", "ledger.json")
RATES = os.environ.get("LEDGER_RATES", "rates.json")
BUDGETS = os.environ.get("LEDGER_BUDGETS", "budgets.json")


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def money(value):
    return str(Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP) + 0)


def load():
    if not os.path.exists(LEDGER):
        return []
    with open(LEDGER) as f:
        text = f.read()
    if text.lstrip().startswith("["):
        entries = json.loads(text)
        save(entries)
        return entries
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def save(entries):
    with open(LEDGER, "w") as f:
        for e in entries:
            f.write(json.dumps(e) + "\n")


def rates():
    data = {}
    if os.path.exists(RATES):
        with open(RATES) as f:
            data = {k: Decimal(str(v)) for k, v in json.load(f).items()}
    data["USD"] = Decimal(1)
    return data


def to_usd(e, table):
    cur = e.get("currency", "USD")
    if cur not in table:
        die(f"no rate for {cur}")
    return (Decimal(e["amount"]) * table[cur]).quantize(CENT, rounding=ROUND_HALF_UP)


def convert(total, code, table):
    if code not in table:
        die(f"no rate for {code}")
    return total / table[code]


def amount(text):
    try:
        value = Decimal(text)
    except Exception:
        die(f"bad amount {text}")
    if not value.is_finite() or value != value.quantize(CENT):
        die(f"bad amount {text}")
    return value


def date(text):
    try:
        datetime.datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        die(f"bad date {text}")
    return text


def cmd_add(a):
    entries = load()
    new_id = max([e["id"] for e in entries], default=0) + 1
    entries.append({"id": new_id, "date": date(a.date) if a.date else datetime.date.today().isoformat(),
                    "amount": str(amount(a.amount)), "description": " ".join(a.description),
                    "category": a.category.lower(), "currency": a.currency.upper()})
    save(entries)
    print(f"added {new_id}")


def find(entries, ident):
    for e in entries:
        if str(e["id"]) == ident:
            return e
    die(f"no entry {ident}")


def cmd_delete(a):
    entries = load()
    entries.remove(find(entries, a.id))
    save(entries)


def cmd_recategorize(a):
    entries = load()
    find(entries, a.id)["category"] = a.category.lower()
    save(entries)


def cmd_list(a):
    for e in sorted(load(), key=lambda e: (e["date"], e["id"])):
        if a.category and e["category"] != a.category.lower():
            continue
        amt = money(e["amount"])
        if e.get("currency", "USD") != "USD":
            amt += " " + e["currency"]
        print(f"{e['id']}\t{e['date']}\t{amt}\t{e['description']}")


def cmd_balance(a):
    table = rates()
    total = sum((to_usd(e, table) for e in load()), Decimal(0))
    print(money(convert(total, a.target.upper(), table)))


def cmd_report(a):
    table = rates()
    totals = {}
    for e in load():
        totals[e["category"]] = totals.get(e["category"], Decimal(0)) + to_usd(e, table)
    for cat in sorted(totals):
        print(f"{cat}\t{money(convert(totals[cat], a.target.upper(), table))}")


def load_budgets():
    if not os.path.exists(BUDGETS):
        return {}
    with open(BUDGETS) as f:
        return json.load(f)


def cmd_budget(a):
    budgets = load_budgets()
    month = a.month or datetime.date.today().strftime("%Y-%m")
    try:
        datetime.datetime.strptime(month, "%Y-%m")
    except ValueError:
        die(f"bad month {month}")
    if a.action == "set":
        cat = a.category.lower()
        plans = [p for p in budgets.get(cat, []) if p["from"] != month]
        plans.append({"from": month, "amount": str(amount(a.amount))})
        budgets[cat] = sorted(plans, key=lambda p: p["from"])
        with open(BUDGETS, "w") as f:
            json.dump(budgets, f, indent=2)
        return
    table = rates()
    year, mon = map(int, month.split("-"))
    prev = f"{year - 1}-12" if mon == 1 else f"{year}-{mon - 1:02d}"
    entries = load()
    for cat in sorted(budgets):
        plans = budgets[cat]
        if plans[0]["from"] > month:
            continue

        def plan_for(m):
            return Decimal([p for p in plans if p["from"] <= m][-1]["amount"])

        def spent_in(m):
            return -sum((to_usd(e, table) for e in entries if e["category"] == cat and e["date"][:7] == m), Decimal(0))

        carry = plan_for(prev) - spent_in(prev) if plans[0]["from"] <= prev else Decimal(0)
        available = plan_for(month) + carry
        spent = spent_in(month)
        print(f"{cat}\t{money(available)}\t{money(spent)}\t{money(available - spent)}")


def cmd_import(a):
    entries = load()
    seen = {(e["date"], e["amount"], e.get("currency", "USD"), e["description"]) for e in entries}
    next_id = max([e["id"] for e in entries], default=0) + 1
    imported = skipped = 0
    with open(a.file, newline="") as f:
        for row in csv.DictReader(f):
            d = datetime.datetime.strptime(row["Date"], "%m/%d/%Y").strftime("%Y-%m-%d")
            amt = str(amount(row["Amount"].replace(",", "")))
            cur = (row.get("Currency") or "USD").upper()
            key = (d, amt, cur, row["Description"])
            if key in seen:
                skipped += 1
                continue
            entries.append({"id": next_id, "date": d, "amount": amt, "description": row["Description"],
                            "category": "uncategorized", "currency": cur})
            next_id += 1
            imported += 1
    save(entries)
    print(f"imported {imported}, skipped {skipped}")


def main():
    parser = argparse.ArgumentParser(prog="ledger.py")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("add")
    p.add_argument("amount")
    p.add_argument("description", nargs="+")
    p.add_argument("--date")
    p.add_argument("--category", default="uncategorized")
    p.add_argument("--currency", default="USD")
    p.set_defaults(func=cmd_add)
    p = sub.add_parser("delete")
    p.add_argument("id")
    p.set_defaults(func=cmd_delete)
    p = sub.add_parser("recategorize")
    p.add_argument("id")
    p.add_argument("category")
    p.set_defaults(func=cmd_recategorize)
    p = sub.add_parser("list")
    p.add_argument("--category")
    p.set_defaults(func=cmd_list)
    for name, func in (("balance", cmd_balance), ("report", cmd_report)):
        p = sub.add_parser(name)
        p.add_argument("--in", dest="target", default="USD")
        p.set_defaults(func=func)
    p = sub.add_parser("budget")
    p.add_argument("action", choices=["set", "status"])
    p.add_argument("category", nargs="?")
    p.add_argument("amount", nargs="?")
    p.add_argument("--from", dest="month")
    p.add_argument("--month", dest="month")
    p.set_defaults(func=cmd_budget)
    p = sub.add_parser("import")
    p.add_argument("file")
    p.set_defaults(func=cmd_import)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
