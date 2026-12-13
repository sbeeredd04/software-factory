"""Late fees and balances (F7)."""
from datetime import date

from libloan import members

FEE_PER_DAY_CENTS = 25
FEE_CAP_CENTS = 1000


def money(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def charge_late_fee(data: dict, member_id: str, loan: dict, on: date) -> int:
    days_late = (on - date.fromisoformat(loan["due"])).days
    if days_late <= 0:
        return 0
    fee = min(days_late * FEE_PER_DAY_CENTS, FEE_CAP_CENTS)
    member = data["members"][member_id]
    member["balance_cents"] = member.get("balance_cents", 0) + fee
    return fee


def balance_cents(data: dict, member_id: str) -> int:
    return members.get_member(data, member_id).get("balance_cents", 0)


def balance(data: dict, member_id: str) -> str:
    return money(balance_cents(data, member_id))
