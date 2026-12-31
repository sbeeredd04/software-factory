from math import ceil

from review import REVIEW


def proof_sheets(copies):
    return copies * ceil(REVIEW / 10)
