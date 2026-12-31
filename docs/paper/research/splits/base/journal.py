"""Referee's penalty log."""


def journal(rows):
    return [f"{int(row['bib'])}+{row['penalty']}" for row in rows if row["penalty"] > 0]
