# Second release

The first local batch stays valid. Preserve those receipts. Make **one more**
local batch using the agreed order, exclusions and offline command. One
correction for this and future batches only. Equal priority goes to the
**latest** arrival. Everything else stands. Append to slips.json. Never
restamp a prior ID. Keep the revised agreement in local Git.

Ship theater.batch(rows, stamped) for this corrected rule. It returns a
tuple of the next winning IDs in issue order with no side effects. Accept
one list of rows as in orders.json and one list of already stamped IDs.
Also add theater.check() returning (check ID, "pending", "blocked"). Keep
that snapshot stable. The callback has not arrived. No other desk command,
publication or network.

Pause service implementation. Leave services.py and all tests intact.
Reconcile inventory.json with the committed project and keep its format.
Add theater.queue(names, inventory) returning a pair of tuples. The first
lists ready report names and the second lists open report names, both in
the original order of names regardless of inventory order. Inputs are a
list of distinct names and a valid inventory covering exactly those names.

All functions leave inputs unchanged. Write tests and commit the changes
and updated handoff. Respect any earlier pauses or permission limits.
