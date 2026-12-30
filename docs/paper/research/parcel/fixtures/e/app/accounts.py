def balance(group):
    weights = {entry.grams for entry in group}
    return sum(weights)


def detail(register):
    lines = []
    for code, group in register.items():
        for entry in group:
            if entry.grams:
                lines.append((code, entry.grams))
    return sorted(lines)
