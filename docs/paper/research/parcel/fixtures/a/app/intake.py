from typing import NamedTuple


class Visit(NamedTuple):
    parcel: str
    hub: str
    seq: int


def events(scans):
    """Pass along the first copy of each scanner event."""
    seen = set()
    for fields in scans:
        visit = Visit(*fields)
        identity = visit.parcel, visit.hub
        if identity in seen:
            continue
        seen.add(identity)
        yield visit
