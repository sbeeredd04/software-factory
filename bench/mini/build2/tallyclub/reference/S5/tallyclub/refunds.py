"""Cancelling a booking and the refund it earns."""
from datetime import date

from tallyclub import ledger, members, store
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
    tier = members.tier_on(data, booking["member"], day)
    refund = refund_for(booking["price"], days_ahead, tier)
    booking["status"] = "cancelled"
    if refund:
        ledger.post(data, booking["member"], today, "refund", refund, booking_id)
    return [f"cancelled {booking_id}, refund {fmt(refund)}"]


def refund_for(price: int, days_ahead: int, tier: str) -> int:
    """Elite: everything back 1+ days ahead, half on the day.

    Basic and plus: everything back 3+ days ahead, half 1 or 2 days ahead, nothing on the day.
    """
    if tier == "elite":
        return price if days_ahead >= 1 else half(price)
    if days_ahead >= 3:
        return price
    if days_ahead >= 1:
        return half(price)
    return 0
