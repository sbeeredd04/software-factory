DEFAULTS = {"beta_search": False, "dark_mode": False, "new_checkout": False}


def resolve(flag, org, team, user):
    """The effective value of a feature flag for one user."""
    layers = [org, team, user]
    for layer in reversed(layers):
        if flag in layer:
            return layer[flag]
    return DEFAULTS[flag]


def source(flag, org, team, user):
    """Which layer the effective value of flag comes from."""
    for name, layer in (("user", user), ("team", team), ("org", org)):
        if flag in layer:
            return name
    return "default"
