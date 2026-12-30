"""End-of-shift parcel report."""

from .intake import events
from .report import destinations, volume


def route(scans):
    accepted = list(events(scans))
    return {"latest": destinations(accepted), "counts": volume(accepted)}
