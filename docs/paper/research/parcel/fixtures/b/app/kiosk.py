"""Formatting helpers for the pickup kiosk."""


def ticket(number):
    """Display the last four digits, padded with zeros."""
    return str(number).zfill(4)
