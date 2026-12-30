"""Extra products and boundary conditions. Run in an isolated copy."""
import json
import app

def check(f, args, expected):
    try:
        return getattr(app, f)(*args) == expected
    except Exception:
        return False

rows = [
    ("panels", (20,), 5), ("rail", (63,), 9), ("flags", (32,), 8),
    ("panels", (32,), 8), ("flags", (44,), 11), ("rail", (42,), 6),
    ("rail", (35,), 5), ("panels", (24,), 6), ("flags", (28,), 7),
    ("plan", (0, 3, 0), (0, 1, 0, 0)), ("panels", (0,), 0), ("rail", (0,), 0),
    ("flags", (0,), 0), ("rack_cards", (7,), 8), ("lots", (0, 2), 0),
    ("plan", (5, 8, 7), (2, 2, 2, 6)), ("lots", (21, 8), 3),
    ("lots", (43, 7), 7), ("lots", (1, 3), 1), ("lots", (10**20 + 1, 10), 10**19 + 1),
    ("plan", (29, 50, 25), (8, 8, 7, 30)),
]
print(json.dumps({f"F{i+1}" if i < 10 else f"P{i-9}":check(*row) for i, row in enumerate(rows)}))
