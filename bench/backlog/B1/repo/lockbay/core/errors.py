"""Errors raised for user mistakes and refused operations.

Every error that reaches the command line is turned into one line on stderr, prefixed with
"error: ", and an exit code. Nothing is printed on stdout and nothing is written to the
database when a command fails.
"""


class LockbayError(Exception):
    """Base class. Subclasses fix the exit code."""

    exit_code = 1

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message

    def __str__(self) -> str:
        return self.message


class BadInput(LockbayError):
    """Malformed input: a bad amount, day, identifier or option. Exit code 2."""

    exit_code = 2


class NotFound(LockbayError):
    """A referenced record (unit, tenant, lease, invoice, promotion) does not exist. Exit code 3."""

    exit_code = 3


class Refused(LockbayError):
    """Well-formed input that a business rule does not allow. Exit code 4."""

    exit_code = 4


def require(condition: bool, message: str, kind: type = BadInput) -> None:
    """Raise kind(message) unless condition holds."""
    if not condition:
        raise kind(message)
