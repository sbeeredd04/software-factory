from math import ceil

from wrap import WRAP


def press_sheets(pages, copies):
    return ceil((pages + WRAP) / 10) * copies
