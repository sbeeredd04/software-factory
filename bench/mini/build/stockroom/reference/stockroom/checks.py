"""Argument checks shared by every operation."""


def check_count(value, minimum: int = 1, what: str = "quantity") -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{what} must be a whole number of at least {minimum}")
    return value


def check_location(value) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("location must be non-blank text")
    return value.strip()
