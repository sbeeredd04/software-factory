"""Helpers for slicing time series. end is exclusive, like a Python slice."""


def window(seq, start, end):
    if start < 0 or end < start:
        raise ValueError("bad window")
    return list(seq[start:end])


def last_n(seq, n):
    return window(seq, len(seq) - n, len(seq))
