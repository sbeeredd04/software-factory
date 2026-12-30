from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    position: int
    grams: int


def read_register(labels):
    register = {}
    for position, (code, grams, voided) in enumerate(labels):
        if voided:
            continue
        register.setdefault(code, []).append(Entry(position, grams))
    return register
