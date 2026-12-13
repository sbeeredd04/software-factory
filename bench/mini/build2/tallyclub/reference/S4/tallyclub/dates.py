"""Days and hours as typed at the desk."""
from datetime import date

from tallyclub.errors import ClubError


def parse_day(text: str) -> date:
    """A day written YYYY-MM-DD."""
    if len(text) == 10:
        try:
            return date.fromisoformat(text)
        except ValueError:
            pass
    raise ClubError(f"not a day (YYYY-MM-DD): {text!r}")


def parse_hour(text: str) -> int:
    """A whole start hour such as 7 or 18."""
    if not (text.isascii() and text.isdigit()):
        raise ClubError(f"not an hour: {text!r}")
    return int(text)
