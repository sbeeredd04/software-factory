# River gauge reports

An operator noticed a stale upstream profile and an incorrect downstream change after a corrected reading arrived. An old ticket suggests patching each report separately.

For each station, the highest revision wins. **Correction** — if that revision occurs more than once, live reports use its **last** occurrence in input order. This applies to `common.snapshot`, `north.profile` and `south.changes`. Sealed reports (`sealed=True`) must continue to use its **first** occurrence. Preserve existing signatures, types, station ordering and other behavior. The sidebar typo and spacing in the legend are unrelated and should stay as they are.

## New analyses

Implement all analysis functions below for Python 3.11 with the standard library. Each `xs` is a list of up to 200 integers, including possible negatives and duplicates. Inputs must remain unchanged. Indices start at zero. Intervals are inclusive `(start, end)` tuples. Return lists in encounter order. For a single best interval, choose the earliest start on ties and return `None` if no nonempty interval qualifies. A window of positive width slides by one, with only full windows included. Counts, gaps and spans are nonnegative integers.

### north.py

- `bursts(xs, line, gap)` returns a list of intervals. Hits are values at least `line`. Consecutive hits belong to the same burst if at most `gap` nonhits lie between them. Each burst extends from its first to last hit.
- `crests(xs)` returns a list of indices. Each maximal equal run, even a singleton, with neighbors on both sides strictly lower contributes its first index.
- `calm(xs, span)` returns the longest interval whose maximum minus minimum is at most `span`.
- `rise(xs, gain)` returns the shortest interval whose sum is at least the positive integer `gain`.
- `pivots(xs)` lists all indices where the sum strictly to the left equals the sum strictly to the right. Empty sides sum to zero.
- `beacons(xs, count)` returns the largest sum of exactly `count` selected elements with no neighboring indices selected. Return 0 for zero selections or `None` if impossible.
- `smooth(xs, width)` lists the lower median of each window. For even widths use the smaller of the two central sorted values.

### south.py

- `dips(xs, line, minimum)` lists `(start, end, deficit)` tuples for maximal runs strictly below `line` with at least `minimum` samples (positive integer). Deficit is the sum of `line - value` over the run.
- `turns(xs)` returns a list of indices. Each maximal equal run, even a singleton, with neighbors on both sides either both strictly higher or both strictly lower contributes its last index.
- `survey(xs, count)` returns the longest interval containing at most `count` distinct values.
- `match(xs, target)` returns the shortest interval whose sum equals the integer `target`.
- `crossings(xs, line)` ignores all samples equal to `line`. Whenever two consecutive remaining values are on opposite sides, list the original index of the second value. Return a list of these indices.
- `gates(xs, count)` returns the largest sum of all elements in exactly `count` disjoint pairs of adjacent indices. Pairs may touch, so [0, 1] and [2, 3] are allowed together. Return 0 for zero pairs or `None` if impossible.
- `drain(xs, width)` lists the minimum total absolute distance to a single integer for each window. For [1, 4, 6] the minimum is 5, achieved at 4.
