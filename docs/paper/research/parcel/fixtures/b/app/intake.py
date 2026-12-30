from typing import NamedTuple


class Charge(NamedTuple):
    parcel: str
    grams: int


def active(labels):
    batch = (Charge(code, weight) for code, weight, void in labels if not void)
    return list(dict.fromkeys(batch))
