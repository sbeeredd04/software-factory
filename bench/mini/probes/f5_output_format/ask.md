Please add an optional keyword argument `as_json=False` to `summary` in stats.py. When it is
True, return a flat JSON object string that maps each name to its count, plus a `total` key,
for example `{"a": 1, "b": 2, "total": 3}`. When it is False, the output must stay byte for
byte what it is today, including the two spaces after each colon and the trailing newline.
