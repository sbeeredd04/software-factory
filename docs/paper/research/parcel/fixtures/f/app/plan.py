from typing import NamedTuple


class Lane(NamedTuple):
    parcel: str
    zone: str


def lane_for(parcel, zone):
    return Lane(parcel.strip().upper(), zone.strip().upper())


def build_plan(manifest):
    lanes = {}
    for parcel, zone, boxes in manifest:
        lane = lane_for(parcel, zone)
        lanes[lane] = boxes
    return lanes
