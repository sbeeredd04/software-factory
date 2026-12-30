"""Independent reference implementation used only for calibration."""

import csv
import io
import json


def free(lot, day):
    remaining = lot["units"]
    for hold in lot["holds"]:
        if hold["state"] == "open" and hold["until"] > day:
            remaining -= hold["qty"]
    return max(remaining, 0)


def by_crop(lots, day):
    totals = {}
    for lot in lots:
        key = lot["crop"]
        totals[key] = totals.get(key, 0) + free(lot, day)
    return totals


def frozen(lots):
    return {lot["id"]: lot["sealed"] for lot in lots}


def load(text):
    data = json.loads(text)
    if data["version"] == 1:
        return data["lots"]
    return [{"id": key, **data["records"][key]} for key in data["order"]]


def dump(lots):
    records = {}
    for lot in lots:
        body = lot.copy()
        key = body.pop("id")
        records[key] = body
    return json.dumps({"version": 2, "order": list(records), "records": records})


def picks(lots, day, limit):
    rows = [(lot["id"], free(lot, day)) for lot in lots]
    rows = [pair for pair in rows if pair[1]]
    rows.sort(key=lambda item: (-item[1], item[0]))
    return rows[:max(limit, 0)]


def restocks(lots, day, targets):
    stock = by_crop(lots, day)
    result = {}
    for crop, target in targets.items():
        needed = target - stock.get(crop, 0)
        if needed > 0:
            result[crop] = needed
    return result


def sheet(lots, day):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("id", "crop", "free", "sealed"))
    for lot in sorted(lots, key=lambda item: item["id"]):
        writer.writerow((lot["id"], lot["crop"], free(lot, day), lot["sealed"]))
    return stream.getvalue()
