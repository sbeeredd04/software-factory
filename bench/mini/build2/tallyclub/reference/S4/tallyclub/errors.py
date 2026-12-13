"""The one error type commands raise when the club rules refuse a request."""


class ClubError(Exception):
    """A refused request; the command line turns it into exit code 2."""
