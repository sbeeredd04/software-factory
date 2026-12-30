"""Reading room booking terms and daily reports."""


def evaluate(case: str) -> dict[str, int | str]:
    room, member, day, period = case.split("_")
    slot = {"archive": 45, "quiet": 60, "study": 90}[room]
    if room == "quiet" and day == "weekend":
        slot = 90

    advance = {"adult": 7, "junior": 3, "scholar": 14}[member]
    if room == "archive":
        advance = min(advance, 7)
    elif member == "scholar" and day == "weekday":
        advance = 21

    desk_required = room == "archive" or member == "junior"
    pages = {"adult": 10, "junior": 5, "scholar": 20}[member]
    if period == "evening":
        pages = min(pages, 10)
    if room == "archive":
        pages = 0

    return {
        "slot_minutes": slot,
        "advance_days": advance,
        "check_in": "desk" if desk_required else "kiosk",
        "print_pages": pages,
    }


def tally(items):
    """Return the total minutes currently committed to reservations."""
    return sum(minutes for status, minutes in items if status in ("booked", "checked_in"))
