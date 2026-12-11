"""Members and their tiers."""

from tallyclub.errors import ClubError

TIERS = ("basic", "plus", "elite")


def check_tier(tier: str) -> None:
    if tier not in TIERS:
        raise ClubError(f"unknown tier {tier!r}; tiers are {', '.join(TIERS)}")


def get(data: dict, member_id: str) -> dict:
    member = data["members"].get(member_id)
    if member is None:
        raise ClubError(f"no member {member_id!r}")
    return member


def join(data: dict, member_id: str, name: str, tier: str) -> list[str]:
    if not member_id.strip() or not name.strip():
        raise ClubError("member id and name must not be blank")
    if member_id in data["members"]:
        raise ClubError(f"member {member_id!r} already exists")
    check_tier(tier)
    data["members"][member_id] = {"name": name, "tier": tier}
    return [f"joined {member_id}"]


def tier_of(data: dict, member_id: str) -> str:
    return get(data, member_id)["tier"]


def listing(data: dict) -> list[str]:
    return [f"{member_id} {member['tier']} {member['name']}"
            for member_id, member in sorted(data["members"].items())]


def set_tier(data: dict, member_id: str, tier: str) -> list[str]:
    member = get(data, member_id)
    check_tier(tier)
    member["tier"] = tier
    return [f"{member_id} is now {tier}"]
