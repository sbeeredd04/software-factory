from datetime import date, datetime


def parse_date(text: str) -> date:
    """Parse a date written as YYYY-MM-DD."""
    return datetime.strptime(text.strip(), "%Y-%m-%d").date()
