"""Dock arrivals in chronological order. Trips are identified by an integer."""
def waiting(events):
    line = []
    for trip, joins in events:
        if joins and trip not in line:
            line.append(trip)
        elif not joins and trip in line:
            line.remove(trip)
    return line


def assigned(events, capacity):
    return waiting(events)[:capacity]
