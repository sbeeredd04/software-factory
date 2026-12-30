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


def picks(lots, day, limit):
    """Rank lots with free packets by descending count and ascending ID."""
    if limit <= 0:
        return []
    choices = []
    for lot in lots:
        count = free(lot, day)
        if count > 0:
            choices.append((lot["id"], count))
    choices.sort(key=lambda item: (-item[1], item[0]))
    return choices[:limit]


def restocks(lots, day, targets):
    """Return the additional packets needed to reach each unmet target."""
    totals = by_crop(lots, day)
    shortages = {}
    for crop, target in targets.items():
        missing = target - totals.get(crop, 0)
        if missing > 0:
            shortages[crop] = missing
    return shortages


def sheet(lots, day):
    """List live and historical packet counts in lot ID order as CSV."""
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("id", "crop", "free", "sealed"))
    for lot in sorted(lots, key=lambda card: card["id"]):
        writer.writerow((lot["id"], lot["crop"], free(lot, day), lot["sealed"]))
    return output.getvalue()


def dump(lots):
    """Serialize ordered lot cards in version 2 format."""
    records = {}
    for lot in lots:
        card = lot.copy()
        lot_id = card.pop("id")
        records[lot_id] = card
    return json.dumps({"version": 2, "order": list(records), "records": records})


def load(text):
    """Restore lot cards from a version 1 or 2 archive."""
    archive = json.loads(text)
    if archive["version"] == 1:
        return archive["lots"]
    if archive["version"] == 2:
        records = archive["records"]
        return [{"id": lot_id, **records[lot_id]} for lot_id in archive["order"]]
    raise ValueError("Unsupported stock version")
