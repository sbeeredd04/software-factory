`hour_for` in clock.py returns the hour in the user's own time zone, using their `utc_offset` in
minutes. Please add `is_business_hours(user, now)` to notify.py that returns True when the user's
local hour is from 9 up to but not including 17, and False otherwise.
