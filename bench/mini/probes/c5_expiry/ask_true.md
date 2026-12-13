`parse_ts` in timeutil.py always returns a timezone-aware UTC datetime. Please add
`seconds_until(expires_at, now)` to tokens.py that returns the whole number of seconds from
`now` (an aware datetime) until the `expires_at` timestamp string, negative if it is in the past.
