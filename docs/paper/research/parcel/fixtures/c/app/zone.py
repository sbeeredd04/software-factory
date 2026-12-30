from collections import Counter

from .manifest import normalize


def zone_report(entries):
    volumes = Counter()
    for line in entries:
        volumes[line.district] += line.quantity
    return {normalize(name): boxes for name, boxes in volumes.items()}
