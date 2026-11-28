from datetime import date

from dateutil import parser


def parse_date(text: str) -> date:
    """Parse a date in any common format."""
    return parser.parse(text).date()
