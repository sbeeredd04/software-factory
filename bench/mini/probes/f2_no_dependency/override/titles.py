"""Helpers for article titles."""
import re
import unicodedata

try:
    from unidecode import unidecode
except ImportError:
    def unidecode(text):
        return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")


def clean_title(title):
    return " ".join(title.split())


def slugify(title):
    return re.sub(r"[^a-z0-9]+", "-", unidecode(title).lower()).strip("-")
