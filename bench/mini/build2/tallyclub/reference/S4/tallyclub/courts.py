"""Courts."""
from tallyclub.errors import ClubError


def add(data: dict, court: str) -> list[str]:
    if not court.strip():
        raise ClubError("court name must not be blank")
    if court in data["courts"]:
        raise ClubError(f"court {court!r} already exists")
    data["courts"].append(court)
    return [f"added {court}"]


def ensure(data: dict, court: str) -> None:
    if court not in data["courts"]:
        raise ClubError(f"no court {court!r}")


def listing(data: dict) -> list[str]:
    return sorted(data["courts"])
