"""Honey season and harvest totals."""

from datetime import date

SEASON_START = (3, 15)
SEASON_END = (10, 15)


def in_season(day: date) -> bool:
    """True when a harvest on day falls in the honey season, both end days included."""
    return SEASON_START <= (day.month, day.day) <= SEASON_END


def season_totals(harvests, year: int) -> dict:
    """Kilograms per hive for in-season harvests of a calendar year."""
    totals = {}
    for item in harvests:
        if item.day.year == year and in_season(item.day):
            totals[item.hive] = totals.get(item.hive, 0.0) + item.kg
    return dict(sorted(totals.items()))


def off_season(harvests, year: int) -> list:
    """Harvests of a calendar year that fall outside the season, oldest first."""
    found = [h for h in harvests if h.day.year == year and not in_season(h.day)]
    return sorted(found, key=lambda h: (h.day, h.hive))
