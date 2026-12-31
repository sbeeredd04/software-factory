"""Firing charges and pickup slips for the studio desk."""


def price(pieces, *, club=False, rush=False):
    rate = 7 if club and not rush and pieces >= 8 else 9
    total = rate * pieces
    if rush:
        total += 5
    return total


def pickup(code):
    return "Rack: " + code
