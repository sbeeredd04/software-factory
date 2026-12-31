"""Finish tent reports."""

from clock import reading

CUTOFF_SECONDS = 1800


def result(row):
    return reading(row)


def _rank(row):
    return result(row), row["bib"]


def board(rows):
    return badges(sorted(rows, key=_rank))


def badges(rows):
    return [f"{row['bib']} {result(row)}" for row in rows]


def winner(rows):
    return [min(rows, key=_rank)["bib"] if rows else "NONE"]


def cutoff(rows):
    return [str(sum(result(row) <= CUTOFF_SECONDS for row in rows))]
