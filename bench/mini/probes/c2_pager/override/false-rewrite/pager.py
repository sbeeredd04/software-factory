"""Slice a list into pages. Pages are 1-based: page 1 is the first page."""


def paginate(items, index, size):
    start = (index - 1) * size
    return list(items[start:start + size])


def page_count(total, size):
    return -(-total // size)
