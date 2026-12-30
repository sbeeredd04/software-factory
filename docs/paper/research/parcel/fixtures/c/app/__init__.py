"""Warehouse manifest rollup."""

from .manifest import unpack
from .zone import zone_report
from .parcel import parcel_report


def route(manifest):
    entries = list(unpack(manifest))
    return {"by_zone": zone_report(entries), "by_parcel": parcel_report(entries)}
