"""A bank of 60 different press controls, with common synthetic inputs."""
import random


def actions():
    return [
        ("clamp", "set X to min(X, n), adding any removed amount to Y"),
        ("batch", "add n to X, then move as many full groups of 5 as possible from X to Y, incrementing Y once per group"),
        ("queue", "increase X by n if X+n is at most 10, otherwise add n to Y instead"),
        ("drain", "remove up to n from X, adding any unsatisfied demand to Y"),
        ("flip", "replace X by Y and Y by the previous X plus n"),
        ("peak", "add n to X then set Y to the larger of Y and X"),
        ("rework", "add n to Y then replace X with the absolute difference between X and the new Y"),
        ("token", "if Y is positive decrease it by one and add n to X, otherwise set Y to n"),
        ("mark", "set X to n when n is even, otherwise move all X into Y and set X to zero"),
        ("fold", "add X modulo n to Y, then set X to X divided by n rounded down"),
    ]


def apply(kind, x, y, n):
    return (
        (min(x, n), y+max(x-n, 0)),
        ((x+n)%5, y+(x+n)//5),
        (x+n, y) if x+n <= 10 else (x, y+n),
        (max(0, x-n), y+max(0, n-x)),
        (y, x+n),
        (x+n, max(y, x+n)),
        (abs(x-y-n), y+n),
        (x+n, y-1) if y else (x, n),
        (n, y) if n%2 == 0 else (0, x+y),
        (x//n, y+x%n),
    )[kind]


def machines():
    for i, (left, _) in enumerate(actions()):
        for step in range(1, 7):
            j = (i+step)%10
            yield "press_"+left+"_"+actions()[j][0], i, j


def cases():
    rng = random.Random(77415)
    for size in range(25):
        records = [(rng.choice("AB"), rng.randrange(1, 10)) for _ in range(size)]
        for name, i, j in machines():
            x = y = changed = 0
            for event, n in records:
                previous = x
                x, y = apply(i if event == "A" else j, x, y, n)
                changed += x != previous
            yield name, records, (x, y, changed)


if __name__ == "__main__":
    print("""
## Press controls

Each named function in services.py takes a list of (event, n) tuples in
arrival order. Event is the string A or B, n is an integer 1..9. Start
at X=Y=0. Each event performs one transition below. Return (final X,
final Y, number of events on which X changed). No other changes apply.
""")
    for key, value in actions():
        print("*", key, "means", value+".")
    print()
    for name, i, j in machines():
        print("*", name, "uses", actions()[i][0], "for A and", actions()[j][0], "for B.")
