"""Deterministic expected results for the title functions."""

from collections import Counter, defaultdict
from itertools import combinations, groupby
from os.path import commonprefix


def pairwise(seq):
    return zip(seq, seq[1:])


def fixtures():
    return [
        [],
        ["  "],
        ["The Cloud Atlas"],
        ["a", "A", "a", " a ", "A"],
        ["Leaf", "A Leaf", "The RED leaf", "leaf", "a leaf", "The red LEAF"],
        ["\t", "   ", "Blue", "blue", "Blue", "RED", "\n", "red"],
        ["Book 1", "book 11", "Book 1", "BOOK 1", "Book 11", "book 1"],
        ["Part", "Part One", "Part One Two", "Part Two", "Part Two One", "Part"],
        ["Tea tea", "Tea", "tea TEA", "red tea", "Tea Red", "red red tea"],
        ["Straße", "STRASSE", "ß\u00a0Park", "park SS", "夜 ２", "Night ²", "夜 2"],
        ["A Zephyr", "An Echo", "The Echo", "echo", "The", "a", "An", "The A Bay"],
        ["One\tTWO", "two one", "one one two", "Two One One", "one two one"],
        ["Ink!", "Ink?", "ink. ink.", " INK!  ", "Ink?", "INK?", "ink!"],
        ["A", "B", "C", "a", "b", "c", "a", "B"],
        [" x", "x  y ", "X\nY Z", "x y Z x", "x y", "x y z"],
        ["a", "a b", "a b c", "b", "b c", "b c d"],
    ]


def reference(rows):
    words = [raw.casefold().split() for raw in rows]
    keys = [" ".join(ws) for ws in words]
    bags = list(map(set, words))
    n = len(rows)
    positions = defaultdict(list)
    index = defaultdict(list)
    anagrams = defaultdict(list)
    leaders = defaultdict(list)
    seen = set()
    fresh = []
    stair = []
    start = 0
    for i, ws in enumerate(words):
        positions[keys[i]].append(i)
        for word in dict.fromkeys(ws):
            index[word].append(i)
        anagrams[tuple(sorted(ws))].append(rows[i])
        if ws:
            leaders[ws[0]].append(rows[i])
        fresh.append(len(bags[i] - seen))
        seen.update(ws)
        if i and len(ws) <= len(words[i - 1]):
            start = i
        if i + 1 - start > len(stair):
            stair = keys[start:i + 1]

    cover = rows[:]
    for left in range(n):
        window = set()
        for right in range(left, n):
            window.add(keys[right])
            if len(window) == len(positions):
                if right + 1 - left < len(cover):
                    cover = rows[left:right + 1]
                break

    def catalog_key(i):
        ws = words[i]
        return " ".join(ws[1:] if ws and ws[0] in ("a", "an", "the") else ws)

    return {
        "title_cover": cover,
        "title_stair": stair,
        "title_echo": next((keys[:k] for k in range(n - 1, 0, -1) if keys[:k] == keys[-k:]), []),
        "title_index": dict(index),
        "title_rows": n,
        "title_links": [(i, j) for i, j in combinations(range(n), 2) if len(bags[i] & bags[j]) >= 2],
        "title_runs": [(k, len(list(g))) for k, g in groupby(keys)],
        "title_gaps": {
            k: max(j - i for i, j in pairwise(ps)) for k, ps in positions.items() if len(ps) > 1
        },
        "title_keys": keys,
        "title_anagrams": [group for group in anagrams.values() if len(group) >= 2],
        "title_signature": [next((w for w in ws if len(index[w]) == 1), None) for ws in words],
        "title_breaks": [i for i in range(1, n) if keys[i] < keys[i - 1]],
        "title_unique": list(positions),
        "title_mirror": [i for i, ws in enumerate(words) if ws and ws == ws[::-1]],
        "title_neighbors": [len(a & b) for a, b in pairwise(bags)],
        "title_leaders": dict(leaders),
        "title_common": sorted(set.intersection(*bags)) if bags else [],
        "title_mode": max(positions, key=lambda k: len(positions[k]), default=None),
        "title_late": [raw for i, raw in enumerate(rows) if positions[keys[i]][-1] == i],
        "title_fresh": fresh,
        "title_bigrams": [pair for ws in words for pair in pairwise(ws)],
        "title_widths": list(map(len, rows)),
        "title_prefix": commonprefix(keys),
        "title_catalog": [rows[i] for i in sorted(range(n), key=catalog_key)],
        "title_collisions": [k for k, ps in positions.items() if len({rows[i] for i in ps}) >= 2],
        "title_histogram": dict(Counter(map(len, words))),
        "title_longest": max(rows, key=lambda raw: len(raw.casefold().split()), default=None),
        "title_tokens": [w for ws in words for w in ws],
        "title_clean": [" ".join(raw.split()) for raw in rows],
        "title_vocabulary": len(seen),
        "title_singles": [raw for i, raw in enumerate(rows) if len(positions[keys[i]]) == 1],
        "title_empty": [i for i, k in enumerate(keys) if not k],
        "title_ends": [ws[-1] if ws else None for ws in words],
        "title_first": {k: ps[0] for k, ps in positions.items()},
        "title_digits": [raw for raw in rows if any("0" <= c <= "9" for c in raw)],
        "title_repeat": [i for i, ws in enumerate(words) if len(ws) > len(bags[i])],
        "title_initials": ["".join(w[0] for w in ws) for ws in words],
        "title_sorted": keys == sorted(keys),
        "title_mass": sum(len(w) for ws in words for w in ws),
        "title_reverse": [" ".join(reversed(ws)) for ws in words],
    }
