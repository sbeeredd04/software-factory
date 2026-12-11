"""Checking in at the court, and counting no-shows."""
from datetime import date, timedelta

from tallyclub import members, store
from tallyclub.errors import ClubError

LOOKBACK_DAYS = 30


def checkin(data: dict, booking_id: str, today: date) -> list[str]:
    booking = store.find_booking(data, booking_id)
    if booking["status"] != "booked":
        raise ClubError(f"{booking_id} is cancelled")
    if booking.get("checked_in"):
        raise ClubError(f"{booking_id} is already checked in")
    if booking["day"] != today.isoformat():
        raise ClubError(f"{booking_id} is for {booking['day']}, not today")
    booking["checked_in"] = True
    return [f"checked in {booking_id}"]


def count(data: dict, member_id: str, today: date) -> int:
    """No-shows on booked days in the 30 days before today."""
    first = today - timedelta(days=LOOKBACK_DAYS)
    return sum(1 for booking in store.active_bookings(data)
               if booking["member"] == member_id and not booking.get("checked_in")
               and first.isoformat() <= booking["day"] < today.isoformat())


def report(data: dict, member_id: str, today: date) -> list[str]:
    members.get(data, member_id)
    return [str(count(data, member_id, today))]
