"""Blocking members who owe too much, and taking payments (F8)."""
import re

from libloan import fees
from libloan.errors import LibraryError

BLOCK_AT_CENTS = 500
AMOUNT = re.compile(r"^(\d+)(?:\.(\d{1,2}))?$")


def check_not_blocked(data: dict, member_id: str) -> None:
    if fees.balance_cents(data, member_id) >= BLOCK_AT_CENTS:
        raise LibraryError(5, f"{member_id} owes {fees.balance(data, member_id)}")


def parse_amount(text: str) -> int:
    match = AMOUNT.match(text.strip())
    if not match:
        raise LibraryError(2, f"not an amount: {text}")
    cents = int(match.group(1)) * 100 + int((match.group(2) or "0").ljust(2, "0"))
    if cents <= 0:
        raise LibraryError(2, "amount must be positive")
    return cents


def pay(data: dict, member_id: str, amount: str) -> str:
    owed = fees.balance_cents(data, member_id)
    cents = parse_amount(amount)
    if cents > owed:
        raise LibraryError(2, f"{member_id} only owes {fees.money(owed)}")
    data["members"][member_id]["balance_cents"] = owed - cents
    return f"balance {fees.money(owed - cents)}"
