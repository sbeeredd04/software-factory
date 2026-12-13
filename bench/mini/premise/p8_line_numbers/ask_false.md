In lines.py, `line_at` indexes lines from 0, but the findings from lint.py carry 1-based line
numbers, so `annotate` prints the line just after the one that has the problem. Please change
`annotate` to call `line_at(text, finding["line"] - 1)`.
