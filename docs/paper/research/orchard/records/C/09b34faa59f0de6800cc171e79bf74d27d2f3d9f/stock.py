"""Packet counts and saved stock lists for the seed exchange."""

import json


def _active(hold, day):
    return hold["state"] == "open" and day < hold["until"]


def free(lot, day):
    """Return how many packets can go to the exchange table today."""
    reserved = sum(hold["qty"] for hold in lot["holds"] if _active(hold, day))
    return max(0, lot["units"] - reserved)


def by_crop(lots, day):
    """Total the available packets for each crop on the list."""
    counts = {}
    for lot in lots:
        crop = lot["crop"]
        counts[crop] = counts.get(crop, 0) + free(lot, day)
    return counts


def frozen(lots):
    """Read back the last sealed counts from the lot cards."""
    return {lot["id"]: lot["sealed"] for lot in lots}


def dump(lots):
    """Write a version 2 archive, keeping lot order separate from record keys."""
    records = {}
    for lot in lots:
        fields = lot.copy()
        lot_id = fields.pop("id")
        records[lot_id] = fields
    return json.dumps({"version": 2, "order": list(records), "records": records})


def load(text):
    """Read version 1 or 2 stock lists in their original order."""
    archive = json.loads(text)
    if archive["version"] == 1:
        return archive["lots"]
    if archive["version"] == 2:
        records = archive["records"]
        return [{"id": lot_id, **records[lot_id]} for lot_id in archive["order"]]
    raise ValueError("Unsupported stock version")
