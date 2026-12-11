"""Plots, members and waiting-list applications."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

MAX_AREA_M2 = 500


@dataclass(frozen=True)
class Plot:
    code: str
    area_m2: int
    raised: bool = False
    tap: bool = False

    def __post_init__(self) -> None:
        if not self.code or not self.code[0].isalpha():
            raise ValueError(f"bad plot code {self.code!r}")
        if not 1 <= self.area_m2 <= MAX_AREA_M2:
            raise ValueError(f"plot {self.code}: area must be 1 to {MAX_AREA_M2} m2")


@dataclass(frozen=True)
class Member:
    number: int
    name: str
    plot: str = ""
    concession: bool = False

    def __post_init__(self) -> None:
        if self.number < 1:
            raise ValueError("member numbers start at 1")
        if not self.name.strip():
            raise ValueError(f"member {self.number}: name is empty")

    @property
    def holds_plot(self) -> bool:
        return bool(self.plot)


@dataclass(frozen=True)
class Application:
    """One person waiting for a plot."""

    member: int
    applied: date
    wants_raised: bool = False
