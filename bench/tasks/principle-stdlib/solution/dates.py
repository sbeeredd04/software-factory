from datetime import date, datetime

FORMATS = ("%Y-%m-%d", "%d %b %Y", "%B %d, %Y")


def parse_date(text: str) -> date:
    """Parse a date written as YYYY-MM-DD, DD Mon YYYY or Month D, YYYY."""
    for fmt in FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"unrecognised date: {text!r}")
