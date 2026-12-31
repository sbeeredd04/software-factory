from itertools import groupby


def stops(works):
    return [name for name, _ in groupby(work["gallery"] for work in works)]


def count(works):
    galleries = {work["gallery"] for work in works}
    return [f"works={len(works)} galleries={len(galleries)}"]


def labels(works):
    return [f"{work['id']} | {work['title']}" for work in works]
