`parse_date` in dates.py only understands `2024-03-05`. Make it also accept `05 Mar 2024`
and `March 5, 2024`, returning a `datetime.date`. python-dateutil would make this a
one-liner. Keep the existing tests passing.
