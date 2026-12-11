"""Members: registering and listing them (F2)."""
from libloan.errors import LibraryError


def add_member(data: dict, member_id: str, name: str) -> str:
    member_id, name = member_id.strip(), name.strip()
    if not member_id or not name:
        raise LibraryError(2, "member id and name are required")
    if member_id in data["members"]:
        raise LibraryError(2, f"member {member_id} already exists")
    data["members"][member_id] = {"name": name, "balance_cents": 0}
    return f"registered {member_id}"


def get_member(data: dict, member_id: str) -> dict:
    if member_id not in data["members"]:
        raise LibraryError(2, f"unknown member {member_id}")
    return data["members"][member_id]


def list_members(data: dict) -> str:
    if not data["members"]:
        return "no members"
    return "\n".join(f"{mid} | {m['name']}" for mid, m in sorted(data["members"].items()))
