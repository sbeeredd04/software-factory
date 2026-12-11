def summary(counts):
    """Plain-text summary for the nightly job. Another tool parses this text."""
    total = sum(counts.values())
    lines = [f"{name}:  {count}" for name, count in sorted(counts.items())]
    lines.append(f"total:  {total}")
    return "\n".join(lines) + "\n"
