"""The loan limit (F6)."""
from libloan.errors import LibraryError

MAX_LOANS = 3


def check_limit(data: dict, member_id: str) -> None:
    count = sum(1 for loan in data["loans"] if loan["member"] == member_id and "returned" not in loan)
    if count >= MAX_LOANS:
        raise LibraryError(4, f"{member_id} already has {MAX_LOANS} books on loan")
