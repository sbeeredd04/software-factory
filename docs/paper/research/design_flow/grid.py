"""Audit the model comparator by enumerating event words without graph search."""

from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "plugins" / "factory"))
try:
    from factory_cli.distinguish import distinguish
finally:
    sys.path.pop(0)

# Event order deliberately opposes both alphabetic and transition insertion order.
EVENTS = ("z", "a")
BOUND = 2 * 2
WORDS = tuple(w for size in range(1, BOUND + 1) for w in product(range(2), repeat=size))


def machine(table):
    """Each edge code is 2 * next state + output. Convert to the public schema."""
    states = {}
    for state in (0, 1):
        row = {}
        for event in (1, 0):
            code = table[2 * state + event]
            row[EVENTS[event]] = [str(code // 2), str(code % 2)]
        states[str(state)] = row
    return {"start": "0", "states": states}


def observations(table):
    """Simulate every word from scratch and record the last observable bit."""
    result = []
    for word in WORDS:
        state = 0
        for event in word:
            edge = table[state * 2 + event]
            state = edge >> 1
        result.append(edge & 1)
    return result


def expected(left, right):
    """Choose the first disagreement, retaining the number of tied shortest words."""
    for i, word in enumerate(WORDS):
        if left[i] != right[i]:
            trace = [EVENTS[event] for event in word]
            count = sum(left[j] != right[j] for j in range(i, len(WORDS))
                        if len(WORDS[j]) == len(word))
            return ("different", trace, str(left[i]), str(right[i])), count
    return ("equivalent", None, None, None), 0


def experiment():
    tables = list(product(range(4), repeat=4))
    models = [machine(table) for table in tables]
    answers = [observations(table) for table in tables]
    counts = {str(size): 0 for size in range(1, BOUND + 1)}
    equivalent = ties = mismatches = 0
    for i, j in product(range(len(models)), repeat=2):
        want, multiplicity = expected(answers[i], answers[j])
        got = distinguish({"schema": 1, "events": list(EVENTS), "left": models[i], "right": models[j]})
        result = (got["result"], got["trace"], got["left"], got["right"])
        mismatches += result != want
        ties += multiplicity > 1
        if want[1] is None:
            equivalent += 1
        else:
            counts[str(len(want[1]))] += 1
    return {
        "schema": 1,
        "machines": len(tables),
        "ordered_pairs": len(models) ** 2,
        "events": list(EVENTS),
        "word_bound": BOUND,
        "words_per_machine": len(WORDS),
        "different": sum(counts.values()),
        "equivalent": equivalent,
        "shortest_length": counts,
        "multiple_shortest_words": ties,
        "mismatches": mismatches,
    }


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2, sort_keys=True))
