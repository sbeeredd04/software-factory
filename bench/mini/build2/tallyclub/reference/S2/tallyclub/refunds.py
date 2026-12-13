"""Cancelling a booking and the refund it earns."""
from datetime import date

from tallyclub import ledger, store
from tallyclub.errors import ClubError
from tallyclub.money import fmt, half


def cancel(data: dict, booking_id: str, today: date) -> list[str]:
    booking = store.find_booking(data, booking_id)
    if booking["status"] != "booked":
        raise ClubError(f"{booking_id} is already cancelled")
    day = date.fromisoformat(booking["day"])
    if day < today:
        raise ClubError(f"{booking_id} is for a day that has gone")
    if booking.get("checked_in"):
        raise ClubError(f"{booking_id} is checked in")
    days_ahead = (day - today).days
    refund = refund_for(booking["price"], days_ahead)
    booking["status"] = "cancelled"
    if refund:
        ledger.post(data, booking["member"], today, "refund", refund, booking_id)
    return [f"cancelled {booking_id}, refund {fmt(refund)}"]


def refund_for(price: int, days_ahead: int) -> int:
    """Everything back 2 or more days ahead, half the day before, nothing on the day."""
    if days_ahead >= 2:
        return price
    if days_ahead == 1:
        return half(price)
    return 0
