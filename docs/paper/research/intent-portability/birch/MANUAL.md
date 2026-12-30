`guests(scans)` lists each visitor once, in order of first arrival. It skips
later scans because the guest list counts people. Use `repeats(scans)` to see
every later scan in order, paired with its position in the full list starting at 1.

For example, with `scans = ["A", "B", "B", "A", "B"]`,

- `guests(scans)` returns `["A", "B"]`.
- `repeats(scans)` returns `[("B", 3), ("A", 4), ("B", 5)]`.
