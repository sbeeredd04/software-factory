"""Holds queues (F9)."""
from libloan import catalog, members
from libloan.errors import LibraryError


def queue(data: dict, isbn: str) -> list:
    return data["holds"].get(isbn, [])


def place_hold(data: dict, member_id: str, isbn: str) -> str:
    members.get_member(data, member_id)
    catalog.get_book(data, isbn)
    waiting = list(queue(data, isbn))
    if member_id in waiting:
        raise LibraryError(2, f"{member_id} already holds {isbn}")
    if any(l["member"] == member_id and l["isbn"] == isbn and "returned" not in l for l in data["loans"]):
        raise LibraryError(2, f"{member_id} already has {isbn}")
    if catalog.on_shelf(data, isbn) > len(waiting):
        raise LibraryError(2, f"a copy of {isbn} is free to borrow")
    waiting.append(member_id)
    data["holds"][isbn] = waiting
    return f"hold placed, position {len(waiting)}"


def check_free_for(data: dict, member_id: str, isbn: str) -> None:
    """Shelf copies are kept for the first members in the queue, one copy each."""
    waiting = queue(data, isbn)
    shelf = catalog.on_shelf(data, isbn)
    if member_id in waiting[:shelf] or shelf > len(waiting):
        return
    raise LibraryError(3, f"every free copy of {isbn} is held for someone else")


def drop_hold(data: dict, member_id: str, isbn: str) -> None:
    waiting = [m for m in queue(data, isbn) if m != member_id]
    if waiting:
        data["holds"][isbn] = waiting
    else:
        data["holds"].pop(isbn, None)


def newly_held_for(data: dict, isbn: str) -> str | None:
    """After a return: the member the returned copy is now kept for, if any."""
    waiting = queue(data, isbn)
    shelf = catalog.on_shelf(data, isbn)
    if 1 <= shelf <= len(waiting):
        return waiting[shelf - 1]
    return None
