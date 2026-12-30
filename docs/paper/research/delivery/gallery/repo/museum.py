def display(events):
    """Map each currently displayed work to its room and last hanging position."""
    visible = {}
    for index, (work, room) in enumerate(events, 1):
        if room:
            visible[work] = (room, index)
        else:
            visible.pop(work, None)
    return visible


def works(events, room):
    """Identifiers in a given room, in lexical order."""
    return sorted(k for k, (r, _) in display(events).items() if r == room)
