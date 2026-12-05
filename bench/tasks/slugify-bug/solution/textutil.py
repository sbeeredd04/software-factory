import re


def slugify(text: str) -> str:
    """Turn text into a URL slug."""
    text = text.lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")
