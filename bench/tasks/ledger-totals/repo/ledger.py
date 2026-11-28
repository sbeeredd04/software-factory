from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    category: str
    amount: float


def total(entries: list[Entry]) -> float:
    """Sum of all amounts, rounded to cents."""
    return round(sum(e.amount for e in entries), 2)
