from store import load_tags


def get_tags():
    """All tags, in the order editors added them (oldest first)."""
    return load_tags()


def tags_for_display():
    """Tags sorted for the tag cloud, ignoring case."""
    tags = get_tags()
    tags.sort(key=str.lower)
    return tags
