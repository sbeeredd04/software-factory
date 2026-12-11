"""Error types."""


class AssignmentError(Exception):
    """A placement was refused; reason names the rule."""

    def __init__(self, reason: str, message: str = "") -> None:
        super().__init__(message or reason)
        self.reason = reason
