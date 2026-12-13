"""Roles (F4)."""


def check(planner, shift, name):
    if shift["role"] and shift["role"] not in planner._people[name]["roles"]:
        return "role"
    return None
