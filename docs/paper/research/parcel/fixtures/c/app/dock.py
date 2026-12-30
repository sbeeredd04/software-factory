"""Dock scheduling helpers."""


def last_slot(start, duration):
    """End hour on a 24-hour clock."""
    return start + duration
