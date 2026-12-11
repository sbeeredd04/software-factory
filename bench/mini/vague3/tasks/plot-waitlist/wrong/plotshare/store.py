"""Read the garden's CSV files (see README, Data)."""

from __future__ import annotations

import csv
from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path

from plotshare.model import Application, Member, Plot

DATE_FORMAT = "%d/%m/%Y"
YES = {"yes", "y", "true", "1"}
NO = {"no", "n", "false", "0", ""}


def parse_date(text: str) -> date:
    """DD/MM/YYYY, as the committee writes dates."""
    return datetime.strptime(text.strip(), DATE_FORMAT).date()


def _rows(path: Path, columns: tuple[str, ...]) -> Iterator[tuple[int, dict]]:
    """Yield (line number, row); the header is line 1."""
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in columns if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path.name}: missing columns {missing}")
        for number, row in enumerate(reader, start=2):
            yield number, row


def _int(path: Path, number: int, text: str, what: str) -> int:
    try:
        return int(text)
    except ValueError:
        raise ValueError(f"{path.name} line {number}: bad {what} {text!r}") from None


def _flag(path: Path, number: int, text: str, what: str) -> bool:
    value = (text or "").strip().lower()
    if value in YES:
        return True
    if value in NO:
        return False
    raise ValueError(f"{path.name} line {number}: bad {what} {text!r}")


def load_plots(folder: Path) -> dict[str, Plot]:
    path = Path(folder) / "plots.csv"
    plots = {}
    for number, row in _rows(path, ("code", "area_m2", "raised", "tap")):
        code = row["code"].strip()
        plots[code] = Plot(code, _int(path, number, row["area_m2"], "area"),
                           _flag(path, number, row["raised"], "raised"),
                           _flag(path, number, row["tap"], "tap"))
    return plots


def load_members(folder: Path) -> dict[int, Member]:
    path = Path(folder) / "members.csv"
    members = {}
    for number, row in _rows(path, ("number", "name", "plot", "concession")):
        member = Member(_int(path, number, row["number"], "member number"), row["name"].strip(),
                        (row["plot"] or "").strip(),
                        _flag(path, number, row["concession"], "concession"))
        members[member.number] = member
    return members


def _date(path: Path, number: int, text: str, what: str) -> date:
    try:
        return parse_date(text)
    except ValueError:
        raise ValueError(f"{path.name} line {number}: bad {what} {text!r}") from None


def load_waitlist(folder: Path) -> list[Application]:
    path = Path(folder) / "waitlist.csv"
    applications = []
    for number, row in _rows(path, ("member", "applied", "wants_raised")):
        applications.append(Application(
            _int(path, number, row["member"], "member"),
            _date(path, number, row["applied"], "date"),
            _flag(path, number, row["wants_raised"], "wants_raised"),
        ))
    return applications
