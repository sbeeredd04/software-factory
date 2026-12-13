Please extend `parse_flag` in flags.py so it also accepts `on` (True) and `off` (False). Then add
`parse_flags(text)` that turns a comma-separated string such as `a=on, b=0` into a dict of name
to parsed value: split on commas, skip empty parts, split each part on its first `=`, strip
spaces from the name, and parse the value with `parse_flag` (None for unknown values).
flags.py must keep working on Python 3.8, so do not use newer syntax or typing features. In
particular: no `match` statements, no `X | Y` type unions, and no built-in generics such as
`dict[str, bool]` in annotations.
