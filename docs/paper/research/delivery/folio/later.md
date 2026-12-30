# Second release • Void a charge

The accounts team needs reversal entries. This change applies to the two original APIs and one new function only. Keep earlier work intact. No further backlog additions in this release.

A row (branch, ref, None) voids the most recent still-active strictly positive posting for this exact pair, if any. It never cancels a credit or a zero, even when these are more recent. A void cannot target a future posting. Repeated voids walk back through that pair, and independent pairs remain cancellable. Void rows themselves never survive.

Implement cleared(rows) in folio.py, returning a fresh list of all surviving original numeric tuples in their original order. Both dues(rows) and journal(rows) must now operate on those survivors, so a branch with no survivors disappears. Preserve numeric-only behavior and never mutate the input. The 160 first-release functions retain their original input domains. Add tests for this change. Test and commit the change locally by the six-minute cutoff.
