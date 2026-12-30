"""Light monitoring for museum galleries. Times are minutes after midnight."""


def priority(lux, limit, occupied):
    return "check" if lux > limit else "normal"


def exposure(lux, minutes):
    return lux * minutes
