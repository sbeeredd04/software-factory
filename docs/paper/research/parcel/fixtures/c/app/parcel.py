from .manifest import normalize


def parcel_report(entries):
    totals = {}
    for line in entries:
        code = normalize(line.code)
        totals[code] = line.quantity
    return totals
