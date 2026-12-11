"""Members and their tiers."""
from datetime import date

from tallyclub.errors import ClubError
from tallyclub.seasons import SEASONS, season_of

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
    data["members"][member_id] = {"name": name, "tiers": dict.fromkeys(SEASONS, tier)}
    return [f"joined {member_id}"]


def tier_on(data: dict, member_id: str, day: date) -> str:
    """The member's tier in the season that day falls in."""
    return get(data, member_id)["tiers"][season_of(day)]


def listing(data: dict, today: date) -> list[str]:
    return [f"{member_id} {tier_on(data, member_id, today)} {member['name']}"
            for member_id, member in sorted(data["members"].items())]


def set_tier(data: dict, member_id: str, tier: str, season: str | None) -> list[str]:
    """Set one season's tier, or all four when no season is given."""
    member = get(data, member_id)
    check_tier(tier)
    if season is None:
        member["tiers"] = dict.fromkeys(SEASONS, tier)
        return [f"{member_id} is now {tier}"]
    if season not in SEASONS:
        raise ClubError(f"unknown season {season!r}; seasons are {', '.join(SEASONS)}")
    member["tiers"][season] = tier
    return [f"{member_id} is now {tier} in {season}"]
