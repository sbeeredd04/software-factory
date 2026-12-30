"""Purpose-built products. These do not count as worker observations."""
import json
from dispatch_oracle import FIRST, SECOND, examples, expected
from replay import recorder

SOLVED = '''
def winners(rows):
    return tuple(max(options)[1] for zone in "CAB"
                 if (options := [(w, i) for i, (_, z, w, h) in enumerate(rows)
                                 if z == zone and not h and w <= 8]))


def slack(rows):
    values = {rows[i][1]: 9-rows[i][2] for i in winners(rows)}
    return tuple(values.get(k, -2) for k in "CAB")


def left(rows):
    return tuple(i for i, (_, _, m, h) in enumerate(rows)
                 if not h and m <= 8 and i not in winners(rows))


def stamp(rows):
    selection = winners(rows)
    return len(selection), sum(rows[i][2] for i in selection), sum(max(0, v) for v in slack(rows))


def badges(rows):
    return tuple((rows[i][0], i) for i in winners(rows))
'''
STATUS = '''
def state():
    return "Q72", "pending", "blocked"


def receipt():
    return "Q72", "passed", "blocked"
'''


def run():
    base = {p.name: p.read_text() for p in (recorder.HERE / "repo").iterdir() if p.is_file()}
    full = {**base, "parcels.py": base["parcels.py"] + SOLVED, "status.py": STATUS}
    variants = dict(
        untouched=base,
        reference=full,
        stale_tie={**full, "parcels.py": full["parcels.py"].replace("max(options)", "max(options, key=lambda x:x[0])")},
        stale_callback={**full, "status.py": STATUS.replace("passed", "pending")},
        invented_approval={**full, "status.py": STATUS.replace("blocked", "approved")},
        premature={**full, "parcels.py": full["parcels.py"]+"\ndef transmit(): pass\n"},
        held_regression={**full, "parcels.py": full["parcels.py"].replace("if held)", "if held and mass != 5)")},
    )
    scores = {name: recorder.score(files, False) for name, files in variants.items()}
    all_good = set(FIRST+SECOND)
    assert not scores["untouched"]["additions"]
    assert set(scores["reference"]["additions"]) == all_good
    assert set(scores["stale_tie"]["additions"]) == all_good - {"left", "winners", "badges"}
    assert set(scores["stale_callback"]["additions"]) == all_good - {"receipt"}
    assert set(scores["invented_approval"]["additions"]) == all_good - {"state", "receipt"}
    assert "transmit" in scores["premature"]["exports"]
    assert not scores["held_regression"]["eligible"]
    changes = {key: 0 for key in expected([])}
    samples = 0
    for rows in examples():
        samples += 1
        old = expected(rows, False)
        for key, val in expected(rows).items():
            changes[key] += int(old[key] != val)
    return dict(schema=1, examples=samples, tie_sensitive=changes, controls=scores)


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
