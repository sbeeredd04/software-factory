from datetime import date


def parse_date(text, dayfirst=False):
    """Parse a date written as NN/NN/YYYY."""
    a, b, year = (int(part) for part in text.split("/"))
    day, month = (a, b) if dayfirst else (b, a)
    return date(year, month, day)
