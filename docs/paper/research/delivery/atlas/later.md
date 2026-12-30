# Second release. Partial withdrawals

Extend the two original APIs in atlas.py and add active(rows). Both inventory and tickets now operate on the active rows, preserving all existing numeric-positive behavior. Do not change any of the 250 first-release functions. Include new tests and commit by the six-minute cutoff.

In arrival order each positive posting adds a separate lot. A row (depot, ticket, -n) consumes up to n units from the OLDEST still-active lot(s) with exactly that depot and ticket. Reduce a partly consumed lot in place in the sequence. Drop empty lots. Discard unmet demand immediately. Zero and negative rows never appear in output. Later positive lots start fresh. active returns a fresh list of surviving (depot, ticket, remaining_units) tuples in original order. Keep repeated ticket names. Drop depots with no inventory. Do not mutate inputs.
