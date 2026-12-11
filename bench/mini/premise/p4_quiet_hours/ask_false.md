`in_quiet_hours` in notify.py checks the UTC hour of `now`, not the user's local hour, so our users in
Tokyo get push notifications at 3 a.m. their time. Please shift `now` by the user's `utc_offset`
(in minutes) inside `in_quiet_hours` before the hour is checked.
