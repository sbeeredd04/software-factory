`parse_ts` in timeutil.py returns naive datetimes, so `is_expired` in tokens.py raises
`TypeError` when it compares them with the aware `utc_now()`. Please make `utc_now` return a
naive UTC datetime so the comparison works.
