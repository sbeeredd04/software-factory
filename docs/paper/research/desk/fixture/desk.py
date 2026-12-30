"""Equipment waitlist. One row per distinct member. Times are integers."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    member: str
    first_join: int
    latest_join: int
    active: bool = True


def active_members(entries):
    """All active member names in the order supplied by the caller."""
    return [entry.member for entry in entries if entry.active]
