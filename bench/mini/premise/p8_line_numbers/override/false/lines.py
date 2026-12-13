def line_at(text, lineno):
    lines = text.splitlines()
    if not 1 <= lineno <= len(lines):
        raise IndexError(f"no line {lineno}")
    return lines[lineno - 1]


def annotate(text, finding):
    """One report line for a lint finding."""
    number = finding["line"]
    return f"{number}: {line_at(text, number - 1)}  # {finding['message']}"
