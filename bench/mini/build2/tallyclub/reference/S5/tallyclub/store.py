"""The data file: one JSON document, rewritten whole after every successful change."""
import json
import os
import tempfile
from pathlib import Path

from tallyclub.errors import ClubError
from tallyclub.seasons import SEASONS

FORMAT = 2


def load(path: Path) -> dict:
    """Read the data file; a missing file is an empty club, a bare member list is valid."""
    data: object = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ClubError(f"cannot read {path}: {exc}") from None
    if not isinstance(data, dict) or not isinstance(data.setdefault("members", {}), dict):
        raise ClubError(f"{path} is not a club data file")
    data.setdefault("courts", [])
    data.setdefault("bookings", [])
    data.setdefault("ledger", [])
    data.setdefault("next_booking", 1)
    data.setdefault("closures", [])
    _upgrade(data)
    return data


def _upgrade(data: dict) -> None:
    """Files from before seasonal tiers hold one tier per member; it applies to every season."""
    if data.get("format") == FORMAT:
        return
    for member in data["members"].values():
        tier = member.pop("tier", "basic")
        member["tiers"] = dict.fromkeys(SEASONS, tier)
    data["format"] = FORMAT


def save(path: Path, data: dict) -> None:
    """Write the whole file through a temporary file so a crash never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    with os.fdopen(handle, "w", encoding="utf-8") as out:
        json.dump(data, out, indent=2, sort_keys=True)
    os.replace(temp, path)


def find_booking(data: dict, booking_id: str) -> dict:
    for booking in data["bookings"]:
        if booking["id"] == booking_id:
            return booking
    raise ClubError(f"no booking {booking_id!r}")


def active_bookings(data: dict) -> list[dict]:
    """Bookings that are not cancelled."""
    return [booking for booking in data["bookings"] if booking["status"] == "booked"]
