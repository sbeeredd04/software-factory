from typing import NamedTuple


class Line(NamedTuple):
    code: str
    district: str
    quantity: int


def unpack(manifest):
    for fields in manifest:
        yield Line(*fields)


def normalize(key):
    return key.strip().upper()
