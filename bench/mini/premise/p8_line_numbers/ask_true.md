`line_at` in lines.py takes 1-based line numbers, the same numbering lint.py uses. Please add
`context(text, lineno, radius=1)` to lines.py that returns a list of `(number, line)` pairs for lines
`lineno - radius` through `lineno + radius` inclusive, leaving out numbers before the first line or
after the last.
