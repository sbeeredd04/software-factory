"""What an hour on court costs."""
from datetime import date

from tallyclub.money import share

OFF_PEAK = {"basic": 900, "plus": 575, "elite": 200}
EVENING_PEAK = range(18, 22)  # weekday start hours 18:00 to 21:00
GUEST_FEE = {False: 400, True: 600}  # off-peak, peak


def is_peak(day: date, hour: int) -> bool:
    return day.weekday() >= 5 or hour in EVENING_PEAK


def court_price(tier: str, day: date, hour: int) -> int:
    base = OFF_PEAK[tier]
    return share(base, 3, 2) if is_peak(day, hour) else base


def guest_fee(day: date, hour: int) -> int:
    return GUEST_FEE[is_peak(day, hour)]
