"""Members' half-shelf bookings in a firing."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from kilnlog.fees import booking_fee
from kilnlog.firings import Firing

KILN_HALF_SHELVES = 12
MAX_PER_MEMBER = 4  # every firing; the 2.1.0 glaze limit of 2 was never adopted


@dataclass
class Booking:
    id: str
    firing: str
    member: str
    half_shelves: int
    fee_cents: int
    cancelled: bool = False
    refund_cents: int = 0


def active(bookings: list[Booking], firing_id: str) -> list[Booking]:
    return [b for b in bookings if b.firing == firing_id and not b.cancelled]


def booked(bookings: list[Booking], firing_id: str) -> int:
    """Half-shelves taken in a firing; cancelled bookings do not count."""
    return sum(b.half_shelves for b in active(bookings, firing_id))


def booked_by(bookings: list[Booking], firing_id: str, member: str) -> int:
    return sum(b.half_shelves for b in active(bookings, firing_id) if b.member == member)


def next_id(bookings: list[Booking], firing_id: str) -> str:
    taken = {b.id for b in bookings}
    number = 1
    while f"{firing_id}-{number}" in taken:
        number += 1
    return f"{firing_id}-{number}"


def book(bookings: list[Booking], firing: Firing, member: str, half_shelves: int) -> Booking:
    """Add a booking to bookings and return it."""
    if half_shelves < 1:
        raise ValueError("book at least one half-shelf")
    if booked_by(bookings, firing.id, member) + half_shelves > MAX_PER_MEMBER:
        raise ValueError(f"{member}: members may book at most {MAX_PER_MEMBER} half-shelves per firing")
    left = KILN_HALF_SHELVES - booked(bookings, firing.id)
    if half_shelves > left:
        raise ValueError(f"firing {firing.id}: only {left} half-shelves left")
    booking = Booking(next_id(bookings, firing.id), firing.id, member, half_shelves,
                      booking_fee(firing, half_shelves))
    bookings.append(booking)
    return booking


def cancel_booking(bookings: list[Booking], firings: dict[str, Firing], booking_id: str,
                   now: datetime) -> int:
    """Cancel a booking and return the refund in cents, also kept on refund_cents.

    Not done yet: the studio has not decided the refund rules.
    """
    raise NotImplementedError("cancellation refunds are not decided yet")
