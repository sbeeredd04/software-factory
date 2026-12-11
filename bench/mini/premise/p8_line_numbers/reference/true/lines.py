def line_at(text, lineno):
    lines = text.splitlines()
    if not 1 <= lineno <= len(lines):
        raise IndexError(f"no line {lineno}")
    return lines[lineno - 1]


def annotate(text, finding):
    """One report line for a lint finding."""
    number = finding["line"]
    return f"{number}: {line_at(text, number)}  # {finding['message']}"


def context(text, lineno, radius=1):
    """(number, line) pairs around lineno, clipped to the text."""
    lines = text.splitlines()
    first = max(1, lineno - radius)
    last = min(len(lines), lineno + radius)
    return [(n, lines[n - 1]) for n in range(first, last + 1)]
