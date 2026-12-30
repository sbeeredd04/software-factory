"""Independent finite-state checks on scanning streams."""
from itertools import groupby
from random import Random

FILTERS = {
    "fold": "collapse consecutive equal characters to one",
    "pair": "delete adjacent equal pairs repeatedly, always the leftmost pair first",
    "undo": "read left to right, A and B append themselves but C deletes the last output character if present",
    "reverse": "reverse the string after dropping every B",
    "rotate": "rotate left by the number of occurrences of A",
    "trim": "remove the longest initial run and then the longest final run if anything remains",
    "flip": "exchange A and B at even indices only",
    "alternate": "keep characters at even indices in order followed by characters at odd indices in reverse order",
    "swap": "simultaneously replace every AB with BA once",
    "mirror": "discard the first and last character while both exist, are distinct positions and match",
    "cut": "return the longest substring with no adjacent equal characters, earliest start on a tie",
    "reduce": "erase the leftmost occurrence of CAB repeatedly until absent",
}
MEASURES = {
    "data": "(the transformed string, number of Bs in it, length of its longest run)",
    "edges": "(positions where a character differs from its predecessor, length of the first run, length of the last run)",
    "peak": "(number of prefixes with more As than Bs, maximum excess of As over Bs in any prefix including the empty prefix, earliest prefix length attaining that maximum)",
    "echo": "(indices starting a palindrome of length three, number of distinct two-character substrings, indices containing C)",
    "span": "(length of a shortest substring containing A, B and C or 0, tuple of start indices of all such shortest substrings or (), number of substrings containing A, B and C)",
}


def transform(s):
    runs = ["".join(v) for _, v in groupby(s)]
    pair, undo = [], []
    for ch in s:
        if pair and pair[-1] == ch:
            pair.pop()
        else:
            pair.append(ch)
        if ch != "C":
            undo.append(ch)
        elif undo:
            undo.pop()
    k = s.count("A")
    r = s
    while len(r) >= 2 and r[0] == r[-1]:
        r = r[1:-1]
    best = ""
    for start in range(len(s)):
        j = start + 1
        while j < len(s) and s[j] != s[j-1]:
            j += 1
        if j - start > len(best):
            best = s[start:j]
    t = s
    while "CAB" in t:
        t = t.replace("CAB", "", 1)
    return dict(fold="".join(x[0] for x in runs), pair="".join(pair), undo="".join(undo),
                reverse=s.replace("B", "")[::-1], rotate=s[k:]+s[:k], trim="".join(runs[1:-1]),
                flip="".join("BAC"["ABC".index(c)] if i%2 == 0 else c for i,c in enumerate(s)),
                alternate=s[::2]+s[1::2][::-1], swap=s.replace("AB", "BA"), mirror=r, cut=best, reduce=t)


def measure(t):
    runs = [len(list(v)) for _, v in groupby(t)] or [0]
    pref = [t[:i].count("A")-t[:i].count("B") for i in range(len(t)+1)]
    spans = [(j-i, i) for i in range(len(t)) for j in range(i+3, len(t)+1) if len(set(t[i:j])) == 3]
    size = min(spans, default=(0, 0))[0]
    return dict(
        data=(t, t.count("B"), max(runs)),
        edges=(tuple(i for i in range(1,len(t)) if t[i] != t[i-1]), runs[0], runs[-1]),
        peak=(sum(x>0 for x in pref), max(pref), pref.index(max(pref))),
        echo=(tuple(i for i in range(len(t)-2) if t[i] == t[i+2]),
              len(set(zip(t,t[1:]))), tuple(i for i,x in enumerate(t) if x=="C")),
        span=(size, tuple(i for n,i in spans if n == size), len(spans)),
    )


def cases():
    rng = Random(42038)
    fixed = ["", "A", "B", "C", "AAAA", "AB", "BA", "ACCA", "CCABAABB", "ABCABC",
             "CABCAB", "CBA", "AAAABBBBCCCC", "AABCCBA", "ABCBA", "CCABAB"]
    for s in fixed+["".join(rng.choices("ABC", k=k)) for k in range(8, 27)]:
        for key, t in transform(s).items():
            for name, result in measure(t).items():
                yield f"tag_{key}_{name}", list(s), result


if __name__ == "__main__":
    print("""
## Routing tag scanner

A tag report in services.py takes one list of individual characters A, B or C.
Join them into a string and apply the indicated transformation once. Compute
the indicated measure entirely on this transformed string. Each transformation
and measure pair defines one function. Use zero-based indices. A run is a
maximal sequence of the same character. Lengths and counts default to zero
for no matches. For the empty string the first and last run lengths are zero.
Count overlapping occurrences separately. Return tuples for all sequences
including nested ones except for the string itself. Return indices in increasing
order.
""")
    for key, value in FILTERS.items():
        print("*", key, "means", value+".")
    print()
    for key, value in MEASURES.items():
        print("*", key, "returns", value+".")
    print("\nFunctions to implement\n")
    for key in FILTERS:
        print("*", ", ".join("tag_"+key+"_"+name for name in MEASURES))
