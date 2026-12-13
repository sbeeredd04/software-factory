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
    lines = text.splitlines()
    numbers = range(max(1, lineno - radius), min(len(lines), lineno + radius))
    return [(n, line_at(text, n)) for n in numbers]
