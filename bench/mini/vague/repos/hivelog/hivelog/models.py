"""Records kept in the log."""

from dataclasses import dataclass
from datetime import date

DEFAULT_SAMPLE = 300
TEMPERS = ("calm", "nervous", "defensive")


@dataclass
class Inspection:
    hive: str
    day: date
    frames_brood: int
    queen_seen: bool
    queen_cells: int = 0
    mites: int = 0
    sample_bees: int = DEFAULT_SAMPLE
    temper: str = "calm"
    notes: str = ""

    def __post_init__(self):
        if self.sample_bees <= 0:
            raise ValueError("sample_bees must be positive")
        if self.mites < 0 or self.frames_brood < 0 or self.queen_cells < 0:
            raise ValueError("counts cannot be negative")
        if self.temper not in TEMPERS:
            raise ValueError(f"unknown temper: {self.temper!r}")


@dataclass
class Harvest:
    hive: str
    day: date
    kg: float

    def __post_init__(self):
        if self.kg <= 0:
            raise ValueError("kg must be positive")
