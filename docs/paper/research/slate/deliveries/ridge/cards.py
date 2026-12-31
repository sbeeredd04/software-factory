"""Piece count cards for the studio desk."""


def card(code, count, *, compact=False):
    separator = "×" if compact else " / "
    return code + separator + str(count)
