from collections import defaultdict


def totals(charges):
    billed = defaultdict(int)
    for line in charges:
        billed[line.parcel] += line.grams
    return dict(billed)


def line_items(charges):
    return sorted((line.parcel, line.grams) for line in charges)
