"""Desk reports: the day sheet, court usage and the leader board."""
from datetime import date

from tallyclub import store
from tallyclub.errors import ClubError


def sheet(data: dict, day: date) -> list[str]:
    rows = sorted((booking for booking in store.active_bookings(data) if booking["day"] == day.isoformat()),
                  key=lambda booking: (booking["hour"], booking["court"]))
    return [_sheet_line(booking) for booking in rows]


def _sheet_line(booking: dict) -> str:
    line = f"{booking['hour']:02d}:00 {booking['court']} {booking['member']}"
    if booking.get("guest"):
        line += f" with {booking['guest']}"
    return line


def _check_range(first: date, last: date) -> None:
    if first > last:
        raise ClubError("the first day is after the last day")


def _in_range(booking: dict, first: date, last: date) -> bool:
    return first.isoformat() <= booking["day"] <= last.isoformat()


def _ranked(counts: dict[str, int]) -> list[str]:
    return [f"{key} {count}" for key, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]


def usage(data: dict, first: date, last: date) -> list[str]:
    _check_range(first, last)
    hours = dict.fromkeys(data["courts"], 0)
    for booking in store.active_bookings(data):
        if _in_range(booking, first, last):
            hours[booking["court"]] = hours.get(booking["court"], 0) + 1
    return _ranked(hours)


def leaders(data: dict, first: date, last: date) -> list[str]:
    _check_range(first, last)
    hours: dict[str, int] = {}
    for booking in store.active_bookings(data):
        if booking.get("checked_in") and _in_range(booking, first, last):
            hours[booking["member"]] = hours.get(booking["member"], 0) + 1
    return _ranked(hours)
