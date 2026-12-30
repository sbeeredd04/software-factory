from collections import defaultdict


def summarize(plan):
    zones = defaultdict(int)
    parcels = defaultdict(int)
    for lane, boxes in plan.items():
        zones[lane.zone] += boxes
        parcels[lane.parcel] += boxes
    return {"by_zone": dict(zones), "by_parcel": dict(parcels)}
