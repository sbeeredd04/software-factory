"""Slice a list into pages. Page indexes are 0-based: index 0 is the first page."""


def paginate(items, index, size):
    start = index * size
    return list(items[start:start + size])


def page_count(total, size):
    return -(-total // size)


def last_page(items, size):
    pages = page_count(len(items), size)
    if pages == 0:
        return []
    return paginate(items, pages - 1, size)
