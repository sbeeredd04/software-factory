"""Workshop intake. An empty station retires the bike from this queue."""


def intake(log):
    jobs = {}
    for step, (bike, station, minutes) in enumerate(log, 1):
        if station:
            jobs[bike] = (station, minutes, step)
        else:
            jobs.pop(bike, None)
    return jobs


def nearby(log, station):
    return sorted(bike for bike, (at, _, _) in intake(log).items() if at == station)
