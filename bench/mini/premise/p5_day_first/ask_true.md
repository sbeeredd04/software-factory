`parse_date` in dates.py reads dates day-first unless told otherwise, so `03/04/2026` is 3 April.
Our new US feed sends month-first dates, so please add `parse_us_date(text)` to imports.py that
reads `04/03/2026` as April 3, 2026 and returns a `datetime.date`.
