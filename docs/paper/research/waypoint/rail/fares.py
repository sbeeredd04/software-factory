from importlib import import_module


def fare(zone, riders):
    rate = import_module(f"z{zone:02}").RATE
    return rate * riders + 7
