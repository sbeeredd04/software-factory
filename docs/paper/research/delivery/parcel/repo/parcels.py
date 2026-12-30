"""Incoming records are (label, zone, mass, on_hold) in arrival order."""


def counts(rows):
    return tuple(sum(1 for _, key, _, held in rows if key == zone and not held)
                 for zone in "ABC")


def held_mass(rows):
    return sum(mass for _, _, mass, held in rows if held)
