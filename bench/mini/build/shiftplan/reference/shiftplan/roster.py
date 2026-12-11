"""The staff list (F1)."""


def add_person(planner, name, roles=(), max_hours=40) -> None:
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name must be non-blank text")
    if name in planner._people:
        raise ValueError(f"{name} already on the staff list")
    if isinstance(roles, str):
        raise ValueError("roles must be a collection of role names")
    roles = set(roles)
    if not all(isinstance(r, str) and r.strip() for r in roles):
        raise ValueError("roles must be non-blank text")
    if isinstance(max_hours, bool) or not isinstance(max_hours, (int, float)) or max_hours <= 0:
        raise ValueError("max_hours must be a positive number")
    planner._people[name] = {"roles": roles, "max_hours": max_hours}
    planner._time_off[name] = set()


def get(planner, name) -> dict:
    if name not in planner._people:
        raise KeyError(name)
    return planner._people[name]


def person(planner, name) -> dict:
    info = get(planner, name)
    return {"name": name, "roles": sorted(info["roles"]), "max_hours": info["max_hours"]}


def people(planner) -> list:
    return sorted(planner._people)
