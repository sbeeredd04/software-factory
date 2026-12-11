"""Seasons of the club year; one winter runs from December into February."""
from datetime import date

SEASONS = ("winter", "spring", "summer", "autumn")
_BY_MONTH = {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
             6: "summer", 7: "summer", 8: "summer", 9: "autumn", 10: "autumn", 11: "autumn"}


def season_of(day: date) -> str:
    return _BY_MONTH[day.month]
