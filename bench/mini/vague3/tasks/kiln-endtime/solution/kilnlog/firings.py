"""Firings on the studio's kilns, and the schedule that keeps them apart."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from kilnlog.cones import cone_temp
from kilnlog.program import Segment, duration_minutes

KINDS = ("bisque", "glaze")
KILNS = ("big", "small")
COOL_TO_C = 760  # end of the glaze program's controlled cool
COOL_GAP = timedelta(hours=12)  # a kiln cools this long after a firing before the next


@dataclass(frozen=True)
class Firing:
    id: str
    kiln: str
    kind: str
    cone: str
    start: datetime
    segments: tuple[Segment, ...]

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError(f"unknown firing kind {self.kind!r}")
        if self.kiln not in KILNS:
            raise ValueError(f"unknown kiln {self.kiln!r}")
        cone_temp(self.cone)
        if not self.segments:
            raise ValueError(f"firing {self.id} has no program")

    @property
    def end(self) -> datetime:
        return self.start + timedelta(minutes=duration_minutes(self.segments))


def bisque_program(cone: str) -> tuple[Segment, ...]:
    return (Segment(80, 600), Segment(150, cone_temp(cone), 10))


def glaze_program(cone: str) -> tuple[Segment, ...]:
    peak = cone_temp(cone)
    return (Segment(120, 600), Segment(180, peak - 100), Segment(60, peak, 15),
            Segment(150, COOL_TO_C))


def standard_firing(firing_id: str, kiln: str, kind: str, cone: str, start: datetime) -> Firing:
    program = bisque_program(cone) if kind == "bisque" else glaze_program(cone)
    return Firing(firing_id, kiln, kind, cone, start, program)


def clashes(a: Firing, b: Firing) -> bool:
    """Two firings clash when they share a kiln and either starts within COOL_GAP of the
    other's run, so the kiln always gets COOL_GAP to cool between them."""
    return a.kiln == b.kiln and a.start < b.end + COOL_GAP and b.start < a.end + COOL_GAP


def schedule(firings: list[Firing], new: Firing) -> list[Firing]:
    """The schedule with new added, in start order; a clash raises ValueError."""
    for other in firings:
        if other.id == new.id:
            raise ValueError(f"firing {new.id} already exists")
        if clashes(other, new):
            raise ValueError(f"firing {new.id} clashes with {other.id} on the {new.kiln} kiln")
    return sorted([*firings, new], key=lambda firing: firing.start)
