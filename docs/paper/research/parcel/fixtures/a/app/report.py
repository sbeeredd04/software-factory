from collections import Counter


def destinations(visits):
    by_parcel = {}
    for visit in sorted(visits, key=lambda item: item.seq):
        by_parcel[visit.parcel] = visit.hub
    return by_parcel


def volume(visits):
    return dict(Counter(visit.hub for visit in visits))
