"""What a booking costs."""

from __future__ import annotations

from kilnlog.cones import is_high_fire
from kilnlog.firings import Firing

HALF_SHELF_CENTS = {"bisque": 375, "glaze": 525}
HIGH_FIRE_CENTS = 150  # extra per half-shelf for cone 8 and hotter


def booking_fee(firing: Firing, half_shelves: int) -> int:
    if half_shelves < 1:
        raise ValueError("book at least one half-shelf")
    each = HALF_SHELF_CENTS[firing.kind]
    if is_high_fire(firing.cone):
        each += HIGH_FIRE_CENTS
    return each * half_shelves
