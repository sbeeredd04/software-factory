"""The one error type every command raises; code is the exit code."""


class WarrantlyError(Exception):
    """A refused command. code 2 is bad input; other codes are named in the README."""

    def __init__(self, message: str, code: int = 2) -> None:
        super().__init__(message)
        self.code = code
