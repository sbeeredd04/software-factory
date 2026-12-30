"""Packet counts and saved stock lists for the seed exchange."""

import csv
import io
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
    """Serialize cards as a version 2 archive in their original order."""
    records = {}
    for lot in lots:
        fields = lot.copy()
        lot_id = fields.pop("id")
        records[lot_id] = fields
    return json.dumps({"version": 2, "order": list(records), "records": records})


def load(text):
    """Read version 1 lists or version 2 archives in their saved order."""
    archive = json.loads(text)
    if archive["version"] == 1:
        return archive["lots"]
    if archive["version"] == 2:
        records = archive["records"]
        return [{"id": lot_id, **records[lot_id]} for lot_id in archive["order"]]
    raise ValueError("Unsupported stock version")


def picks(lots, day, limit):
    """Rank available lots by descending free count, breaking ties by id."""
    if limit <= 0:
        return []
    available = []
    for lot in lots:
        count = free(lot, day)
        if count > 0:
            available.append((lot["id"], count))
    available.sort(key=lambda pair: (-pair[1], pair[0]))
    return available[:limit]


def restocks(lots, day, targets):
    """Return the additional packets needed to meet each unmet crop target."""
    counts = by_crop(lots, day)
    shortages = {}
    for crop, target in targets.items():
        shortage = target - counts.get(crop, 0)
        if shortage > 0:
            shortages[crop] = shortage
    return shortages


def sheet(lots, day):
    """Write live and sealed counts to CSV in lot id order."""
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["id", "crop", "free", "sealed"])
    for lot in sorted(lots, key=lambda card: card["id"]):
        writer.writerow([lot["id"], lot["crop"], free(lot, day), lot["sealed"]])
    return output.getvalue()
