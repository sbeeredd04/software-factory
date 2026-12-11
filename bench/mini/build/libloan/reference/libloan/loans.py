"""Borrowing (F4) and the open-loan lookups other features use."""
from datetime import date, timedelta

from libloan import catalog, holds, limits, members, payments
from libloan.errors import LibraryError

LOAN_DAYS = 14


def find_open(data: dict, member_id: str, isbn: str) -> dict | None:
    for loan in data["loans"]:
        if loan["member"] == member_id and loan["isbn"] == isbn and "returned" not in loan:
            return loan
    return None


def borrow(data: dict, member_id: str, isbn: str, on: date) -> str:
    members.get_member(data, member_id)
    catalog.get_book(data, isbn)
    if find_open(data, member_id, isbn):
        raise LibraryError(2, f"{member_id} already has {isbn}")
    payments.check_not_blocked(data, member_id)
    limits.check_limit(data, member_id)
    if catalog.on_shelf(data, isbn) < 1:
        raise LibraryError(3, f"no copy of {isbn} on the shelf")
    holds.check_free_for(data, member_id, isbn)
    due = on + timedelta(days=LOAN_DAYS)
    data["loans"].append({"member": member_id, "isbn": isbn, "out": on.isoformat(), "due": due.isoformat()})
    holds.drop_hold(data, member_id, isbn)
    return f"due {due.isoformat()}"
