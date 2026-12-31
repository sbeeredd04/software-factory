"""Line formats consumed by the field clients."""

from clock import reading


def feed(rows):
    return [f"{row['bib']} {reading(row)}" for row in rows]


def tower(rows):
    return [f"{row['bib']} {row['finish']}" for row in rows]
