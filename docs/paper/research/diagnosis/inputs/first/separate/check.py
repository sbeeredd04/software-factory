import app

CASES = [
    ("panels", (4,), 1), ("rail", (14,), 2), ("flags", (12,), 3),
    ("panels", (16,), 4), ("flags", (8,), 2), ("rail", (7,), 1),
    ("rail", (28,), 4), ("panels", (8,), 2), ("flags", (4,), 1),
    ("rack_cards", (0,), 0), ("panels", (1,), 1), ("rail", (4,), 1),
    ("flags", (6,), 2), ("rack_cards", (1,), 2), ("lots", (0, 4), 0),
    ("plan", (3, 1, 2), (1, 1, 1, 4)), ("lots", (5, 3), 2),
]
bad = 0
for name, args, expected in CASES:
    got = getattr(app, name)(*args)
    bad += (got != expected)
    print("PASS" if got == expected else "FAIL", name, args, "expected", expected, "got", got)
raise SystemExit(int(bool(bad)))
