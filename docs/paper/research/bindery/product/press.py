from math import ceil


def press_sheets(pages, copies):
    return ceil(pages / 10) * copies
