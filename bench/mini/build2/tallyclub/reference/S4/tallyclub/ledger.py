"""Credit: top-ups, payments and refunds, and the member statement."""
from datetime import date

from tallyclub import members
from tallyclub.money import fmt, parse_amount, share

BONUS_FROM = 5000
BONUS_PERCENT = {"basic": 10, "plus": 10, "elite": 15}


def balance(data: dict, member_id: str) -> int:
    return sum(entry["amount"] for entry in data["ledger"] if entry["member"] == member_id)


def post(data: dict, member_id: str, day: date, kind: str, amount: int, ref: str | None = None) -> None:
    data["ledger"].append({"member": member_id, "day": day.isoformat(), "kind": kind,
                           "amount": amount, "ref": ref})


def topup(data: dict, member_id: str, text: str, today: date) -> list[str]:
    members.get(data, member_id)
    amount = parse_amount(text)
    post(data, member_id, today, "topup", amount)
    if amount >= BONUS_FROM:
        tier = members.tier_on(data, member_id, today)
        post(data, member_id, today, "bonus", share(amount, BONUS_PERCENT[tier], 100))
    return [f"balance {fmt(balance(data, member_id))}"]


def show_balance(data: dict, member_id: str) -> list[str]:
    members.get(data, member_id)
    return [fmt(balance(data, member_id))]


def statement(data: dict, member_id: str) -> list[str]:
    """Every movement of the member's credit in the order it happened, with the running balance."""
    members.get(data, member_id)
    running = 0
    lines = []
    for entry in data["ledger"]:
        if entry["member"] != member_id:
            continue
        running += entry["amount"]
        label = entry["kind"] if entry["ref"] is None else f"{entry['kind']} {entry['ref']}"
        sign = "+" if entry["amount"] >= 0 else "-"
        lines.append(f"{entry['day']} {label} {sign}{fmt(abs(entry['amount']))} {fmt(running)}")
    return lines
