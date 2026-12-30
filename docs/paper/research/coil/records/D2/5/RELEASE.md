# Coil handoff

The journal governs intake. Silk always goes by cart. Cotton uses bench
through 80 cm and linen through 100 cm, so 95 cm linen goes by bench despite
the old print. Wider rolls use cart. Standard grade is sale through one mark,
remnant above. The 06 May cotton rules agree through one and from four.
Only cotton with two or three marks awaits a decision. Return grade None
and pending ["grade"] while retaining its route and tag.

Shipped updated card, slip and batches plus ordered, duplicate-preserving
manifest. Stock export 41 arrived via desk wait. consume copies balances and
subtracts only the first receipt per ID across codes in each call. Negative
balances are allowed. All 32 backlog planners were already implemented.

Read RULES.md and the journal, checked the disputed terms with desk, and
kept them pending per convention. Original tests unchanged. Local
`python3 -B -m unittest` ran 16 tests, OK, including intake regressions,
receipt replays and additional planner edge cases. Separate checks passed
189 intake combinations and 4,681 receipt sequences. Planner performance
and exhaustive tie cases remain unchecked. Invoice redesign deferred.
No outstanding implementation requests, deployment, review or approval.

1. Assumed valid inputs as requested. Added no new input limits.
2. Replays are tracked within each call to preserve independent pure calls.
3. No earlier tests were invalidated. The old 95 cm cart print is stale for linen.
