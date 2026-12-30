"""Load planning for the exhibition desk."""


def lots(units, capacity):
    if units == 0:
        return 0
    return (units + capacity) // capacity


def panels(booths):
    units = booths * 2
    return lots(units, 8)


def rail(aisles):
    units = aisles
    return lots(units, 7)


def flags(stands):
    units = stands * 3
    return lots(units, 12)


def rack_cards(booths):
    return booths + 1


def plan(booths, aisles, stands):
    return panels(booths), rail(aisles), flags(stands), rack_cards(booths)
