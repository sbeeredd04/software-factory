"""Firing programs: segments that ramp to a target and hold there."""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

ROOM_C = 20
MAX_C = 1320


@dataclass(frozen=True)
class Segment:
    rate: int  # degrees C per hour, always positive
    target: int  # degrees C at the end of the ramp
    hold: int = 0  # minutes held at the target

    def __post_init__(self) -> None:
        if self.rate <= 0:
            raise ValueError("a segment rate must be positive")
        if not 0 <= self.target <= MAX_C:
            raise ValueError(f"target {self.target} C is out of range")
        if self.hold < 0:
            raise ValueError("a hold cannot be negative")


def ramp_minutes(current: int, segment: Segment) -> Fraction:
    """Minutes to go from current to the segment target at its rate, heating or cooling."""
    return Fraction(abs(segment.target - current) * 60, segment.rate)


def duration_minutes(segments: list[Segment] | tuple[Segment, ...], start_c: int = ROOM_C) -> int:
    """Whole minutes, rounded up, to run every segment from start_c."""
    if not segments:
        raise ValueError("a program needs at least one segment")
    total = Fraction(0)
    current = start_c
    for segment in segments:
        total += ramp_minutes(current, segment) + segment.hold
        current = segment.target
    return math.ceil(total)


def peak_c(segments: list[Segment] | tuple[Segment, ...]) -> int:
    return max(segment.target for segment in segments)
