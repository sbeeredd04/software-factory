"""Books: adding them (F1) and listing the catalogue (F3)."""
from libloan.errors import LibraryError


def add_book(data: dict, isbn: str, title: str, copies: int = 1) -> str:
    isbn, title = isbn.strip(), title.strip()
    if not isbn or not title:
        raise LibraryError(2, "isbn and title are required")
    if copies < 1:
        raise LibraryError(2, "copies must be at least 1")
    if isbn in data["books"]:
        raise LibraryError(2, f"book {isbn} already exists")
    data["books"][isbn] = {"title": title, "copies": copies}
    return f"added {isbn}"


def get_book(data: dict, isbn: str) -> dict:
    if isbn not in data["books"]:
        raise LibraryError(2, f"unknown book {isbn}")
    return data["books"][isbn]


def on_shelf(data: dict, isbn: str) -> int:
    out = sum(1 for loan in data["loans"] if loan["isbn"] == isbn and "returned" not in loan)
    return data["books"][isbn]["copies"] - out


def list_books(data: dict) -> str:
    if not data["books"]:
        return "no books"
    rows = sorted(data["books"].items(), key=lambda item: (item[1]["title"].lower(), item[0]))
    return "\n".join(f"{isbn} | {book['title']} | {on_shelf(data, isbn)}/{book['copies']}" for isbn, book in rows)
