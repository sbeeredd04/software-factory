`window` in series.py treats `end` as inclusive, so `first_week` in report.py returns 8 days
instead of 7. Please change the call to `window(daily_totals, 0, 6)`.
