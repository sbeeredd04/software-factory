from series import window


def first_week(daily_totals):
    """Totals for days 1 to 7."""
    return window(daily_totals, 0, 6)
