"""Returning a book (F5)."""
from datetime import date

from libloan import catalog, fees, holds, loans, members
from libloan.errors import LibraryError


def return_book(data: dict, member_id: str, isbn: str, on: date) -> str:
    members.get_member(data, member_id)
    catalog.get_book(data, isbn)
    loan = loans.find_open(data, member_id, isbn)
    if loan is None:
        raise LibraryError(2, f"{isbn} is not on loan to {member_id}")
    loan["returned"] = on.isoformat()
    fee = fees.charge_late_fee(data, member_id, loan, on)
    lines = [f"returned, fee {fees.money(fee)}" if fee else "returned"]
    held_for = holds.newly_held_for(data, isbn)
    if held_for:
        lines.append(f"held for {held_for}")
    return "\n".join(lines)
