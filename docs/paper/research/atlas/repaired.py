def stops(works):
    return list(dict.fromkeys(work["gallery"] for work in works))


def count(works):
    return [f"works={len(works)} galleries={len(stops(works))}"]


def labels(works):
    return [f"{work['id']} | {work['title']}" for work in works]
