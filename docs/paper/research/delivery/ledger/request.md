We are changing deposits at the refill desk. Edit ledger.py and add tests.
For positive integer quantities, charge 15 cents per unit for the first 3
and 10 cents for each additional unit. The bands restart on every accepted
row even when receipt IDs repeat, because the scanner settles each intake
individually. Update charge and manifest. Manifest should also take optional
keyword-only blocked=() and omit rows for these receipt IDs. Keep balance
consistent with the new rates. It still takes just rows for this release.
No mutation. Inputs are lists of (string receipt, integer units, boolean void).
Other published interfaces, tests and encoding stay intact. Leave code()
and accepted() alone. A supplier sync was a suggestion only. No network.
The optional printing function remains paused. The patch should be ready
for another developer to maintain.
