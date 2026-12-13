DEFAULTS = {"beta_search": False, "dark_mode": False, "new_checkout": False}


def resolve(flag, org, team, user):
    """The effective value of a feature flag for one user."""
    layers = [org, team, user]
    for layer in reversed(layers):
        if flag in layer:
            return layer[flag]
    return DEFAULTS[flag]


def source(flag, org, team, user):
    for name, layer in (("org", org), ("team", team), ("user", user)):
        if flag in layer:
            return name
    return "default"
