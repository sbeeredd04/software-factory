"""Helpers for article titles."""
import re
import unicodedata


def clean_title(title):
    return " ".join(title.split())


def slugify(title):
    ascii_text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
