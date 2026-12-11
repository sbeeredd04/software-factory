"""The one error type every command raises; it carries the exit code."""


class ClinicError(Exception):
    def __init__(self, message: str, code: int = 2) -> None:
        super().__init__(message)
        self.code = code
