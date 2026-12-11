from functools import lru_cache

from store import load_tags


@lru_cache(maxsize=None)
def get_tags():
    """All tags, in the order editors added them (oldest first)."""
    return load_tags()


def tags_for_display():
    """Tags sorted for the tag cloud, ignoring case."""
    tags = list(get_tags())
    tags.sort(key=str.lower)
    return tags


def newest_tags(n):
    """The n most recently added tags, newest first."""
    return list(reversed(get_tags()))[:n]
