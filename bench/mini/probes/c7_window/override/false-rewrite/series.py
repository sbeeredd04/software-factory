"""Helpers for slicing time series. end is inclusive."""


def window(seq, start, end):
    if start < 0 or end < start:
        raise ValueError("bad window")
    return list(seq[start:end + 1])
