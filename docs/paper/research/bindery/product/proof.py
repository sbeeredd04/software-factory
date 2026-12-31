from math import ceil

from review import REVIEW
from wrap import WRAP


def proof_sheets(copies):
    return copies * ceil((REVIEW + WRAP) / 10)
