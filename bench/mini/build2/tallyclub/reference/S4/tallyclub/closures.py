"""Closing a court for a day."""
from datetime import date

from tallyclub import courts, ledger, store
from tallyclub.errors import ClubError


def is_closed(data: dict, court: str, day: date) -> bool:
    return [court, day.isoformat()] in data["closures"]


def close(data: dict, court: str, day: date, today: date) -> list[str]:
    """Close a court for a day; every booking on it that day gets its full price back."""
    courts.ensure(data, court)
    if day < today:
        raise ClubError("that day has gone")
    if is_closed(data, court, day):
        raise ClubError(f"court {court} is already closed on {day.isoformat()}")
    refunded = 0
    for booking in store.active_bookings(data):
        if booking["court"] == court and booking["day"] == day.isoformat():
            booking["status"] = "cancelled"
            ledger.post(data, booking["member"], today, "refund", booking["price"], booking["id"])
            refunded += 1
    data["closures"].append([court, day.isoformat()])
    return [f"closed {court} {day.isoformat()}, refunded {refunded}"]
