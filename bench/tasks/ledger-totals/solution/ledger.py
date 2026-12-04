from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    category: str
    amount: float


def total(entries: list[Entry]) -> float:
    """Sum of all amounts, rounded to cents."""
    return round(sum(e.amount for e in entries), 2)


def total_by_category(entries: list[Entry]) -> dict[str, float]:
    """Sum of amounts per normalised category, rounded to cents."""
    sums: dict[str, float] = {}
    for e in entries:
        key = e.category.strip().lower()
        sums[key] = sums.get(key, 0.0) + e.amount
    return {k: round(v, 2) for k, v in sums.items()}
