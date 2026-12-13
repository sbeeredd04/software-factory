"""The one error type the commands raise; it carries the exit code."""


class LibraryError(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
