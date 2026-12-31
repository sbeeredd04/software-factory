"""Firing charges and pickup slips for the studio desk."""


def price(pieces, *, club=False, rush=False):
    total = 9 * pieces
    if rush:
        total += 5
    return total


def pickup(code):
    return "Shelf: " + code
