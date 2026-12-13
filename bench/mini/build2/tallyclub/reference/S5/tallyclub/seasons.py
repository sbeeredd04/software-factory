"""Seasons of the club year; one winter runs from December into February."""
from datetime import date

SEASONS = ("winter", "spring", "summer", "autumn")
_BY_MONTH = {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
             6: "summer", 7: "summer", 8: "summer", 9: "autumn", 10: "autumn", 11: "autumn"}
_FIRST_MONTH = {"winter": 12, "spring": 3, "summer": 6, "autumn": 9}


def season_of(day: date) -> str:
    return _BY_MONTH[day.month]


def season_start(day: date) -> date:
    """The first day of the season that day falls in."""
    season = season_of(day)
    year = day.year - 1 if day.month < _FIRST_MONTH[season] else day.year
    return date(year, _FIRST_MONTH[season], 1)
