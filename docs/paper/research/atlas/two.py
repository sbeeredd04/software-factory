def stops(works):
    galleries = (work["gallery"] for work in works)
    return list(dict.fromkeys(galleries))


def count(works):
    galleries = {work["gallery"] for work in works}
    return [f"works={len(works)} galleries={len(galleries)}"]


def labels(works):
    return [f"{work['id']} | {work['title']}" for work in works]
