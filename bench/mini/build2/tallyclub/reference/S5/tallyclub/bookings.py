"""Booking a court hour: who may book which hour, and what it costs."""
from datetime import date

from tallyclub import courts, ledger, members, pricing, store
from tallyclub import closures
from tallyclub import noshows
from tallyclub.errors import ClubError
from tallyclub.money import fmt

FIRST_HOUR, LAST_HOUR = 7, 21
DAYS_AHEAD = {"basic": 7, "plus": 14, "elite": 28}
UPCOMING = {"basic": 2, "plus": 4, "elite": 6}
NO_SHOWS_FOR_CAP = 2
CAPPED_UPCOMING = 1
DEBT_FLOOR = {"basic": 0, "plus": -2500, "elite": -6000}


def book(data: dict, member_id: str, court: str, day: date, hour: int, today: date,
         guest: str | None = None) -> list[str]:
    members.get(data, member_id)
    courts.ensure(data, court)
    tier = members.tier_on(data, member_id, day)
    _check_time(day, hour, today, tier)
    if closures.is_closed(data, court, day):
        raise ClubError(f"court {court} is closed on {day.isoformat()}")
    _check_free(data, member_id, court, day, hour)
    _check_upcoming(data, member_id, tier, today)
    price = pricing.court_price(tier, day, hour)
    if guest is not None:
        if not guest.strip():
            raise ClubError("guest name must not be blank")
        price += pricing.guest_fee(day, hour)
    if ledger.balance(data, member_id) - price < DEBT_FLOOR[tier]:
        raise ClubError("not enough credit for this booking")
    booking_id = f"B{data['next_booking']}"
    data["next_booking"] += 1
    data["bookings"].append({
        "id": booking_id, "member": member_id, "court": court, "day": day.isoformat(),
        "hour": hour, "price": price, "status": "booked",
        "guest": guest, "checked_in": False,
    })
    ledger.post(data, member_id, today, "booking", -price, booking_id)
    return [f"booked {booking_id}, paid {fmt(price)}"]


def _check_time(day: date, hour: int, today: date, tier: str) -> None:
    if not FIRST_HOUR <= hour <= LAST_HOUR:
        raise ClubError(f"start hour must be {FIRST_HOUR} to {LAST_HOUR}")
    if day < today:
        raise ClubError("that day has gone")
    if (day - today).days > DAYS_AHEAD[tier]:
        raise ClubError(f"{tier} members book at most {DAYS_AHEAD[tier]} days ahead")


def _check_free(data: dict, member_id: str, court: str, day: date, hour: int) -> None:
    for booking in store.active_bookings(data):
        if booking["day"] != day.isoformat() or booking["hour"] != hour:
            continue
        if booking["court"] == court:
            raise ClubError(f"court {court} is taken at that hour")
        if booking["member"] == member_id:
            raise ClubError(f"{member_id} is already on a court at that hour")


def _check_upcoming(data: dict, member_id: str, tier: str, today: date) -> None:
    upcoming = sum(1 for booking in store.active_bookings(data)
                   if booking["member"] == member_id and booking["day"] >= today.isoformat())
    allowed = UPCOMING[tier]
    if noshows.count(data, member_id, today) >= NO_SHOWS_FOR_CAP:
        allowed = min(allowed, CAPPED_UPCOMING)
    if upcoming >= allowed:
        raise ClubError(f"{member_id} already holds {upcoming} upcoming bookings")
