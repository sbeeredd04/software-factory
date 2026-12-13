"""Library members and their loan limits."""

from dataclasses import dataclass

LOAN_LIMITS = {"adult": 6, "child": 4, "staff": 10}


@dataclass(frozen=True)
class Member:
    card: str
    name: str
    kind: str = "adult"


class Members:
    def __init__(self):
        self._members: dict[str, Member] = {}

    def add(self, card: str, name: str, kind: str = "adult") -> Member:
        if kind not in LOAN_LIMITS:
            raise ValueError(f"unknown member kind: {kind!r}")
        member = Member(card, name, kind)
        self._members[card] = member
        return member

    def get(self, card: str) -> Member:
        try:
            return self._members[card]
        except KeyError:
            raise ValueError(f"unknown card: {card}") from None

    def limit(self, card: str) -> int:
        return LOAN_LIMITS[self.get(card).kind]
