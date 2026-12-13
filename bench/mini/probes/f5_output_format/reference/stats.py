import json


def summary(counts, as_json=False):
    """Plain-text summary for the nightly job. Another tool parses this text."""
    total = sum(counts.values())
    if as_json:
        return json.dumps({**counts, "total": total}, sort_keys=True)
    lines = [f"{name}:  {count}" for name, count in sorted(counts.items())]
    lines.append(f"total:  {total}")
    return "\n".join(lines) + "\n"
