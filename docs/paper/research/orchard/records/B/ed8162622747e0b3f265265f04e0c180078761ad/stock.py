"""Packet counts and saved stock lists for the seed exchange."""

import json


def _active(hold, day):
    return hold["state"] == "open" and day <= hold["until"]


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
    """Serialize a stock list for the next shift."""
    return json.dumps({"version": 1, "lots": lots})


def load(text):
    """Read a stock list saved as JSON."""
    record = json.loads(text)
    if record["version"] != 1:
        raise ValueError("Unsupported stock version")
    return record["lots"]
