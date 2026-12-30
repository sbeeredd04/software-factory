# One release for the store kiosk

Add these twelve independent capabilities to Kiosk in app.py. Preserve all existing behavior.
Apply the existing validation and error rules to every method. An error leaves the entire
store unchanged, including receipt numbering. Use ValueError for invalid arguments except
unknown receipt numbers, which raise KeyError. Numeric inputs are integers. Use exact
integer arithmetic at any size. A rate is in basis points from 0 to 10000 inclusive.
A retained unit is one not currently returned. Always use booked prices for retained units.
Methods 1 through 7 are read-only. The rest update the same records as the existing API.

1. quote(basket, rate) returns the cost of a valid new basket at current prices after
   subtracting a discount. Round the discount down to whole cents once on the basket total.
2. tax(number, rate) returns just the tax on the current receipt balance. Round to the
   nearest cent with exact halves rounded up. Never round per line.
3. installments(number, n) divides the balance into n payments as evenly as possible.
   Return a list in payment order, larger payments first. Allow zero amounts. Reject n below 1.
4. savings(number) returns the promotion value in cents if the cheapest one third of
   retained units on that receipt are free. Round the unit count down. Count duplicates
   individually. Work with grouped quantities even for baskets of a billion units.
5. inventory() returns a dict keyed by every SKU in the store, including unsold items.
   Each value is a tuple (retained units, returned units, retained value in cents)
   aggregated across all receipts at their respective prices.
6. leaders(limit) returns up to limit (buyer, net spend) pairs with positive spend, ordered
   by descending spend then buyer ascending. Allow zero limit. Reject negative limits.
7. find(buyer, sku) returns receipt numbers newest first for that buyer where at least
   one unit of sku is retained. Unknown buyer gives an empty list. Reject unknown SKU.
8. return_all(number) refunds every retained unit on the receipt. Return cents refunded
   this time, including zero on a repeat.
9. undo(number, sku, qty) reverses a return on that receipt. Restore qty units to retained
   status and return cents restored. Reject missing items, nonpositive quantities or more
   than currently returned. Partial reversals are allowed.
10. refund_many(rows) processes a list of (number, sku, qty) tuples in order, including
    repeated items, as one atomic transaction. Return total refunded cents, zero for no rows.
11. exchange(number, sku, qty, basket) refunds those units and books one new sale at
    current prices for the same buyer. Return (new receipt number, new sale value minus
    amount refunded). A negative difference is valid. Validate the whole transaction.
12. reassign(number, buyer) moves a receipt with positive balance to another buyer.
    Return the previous buyer. Reject a fully returned receipt or the same buyer.
    Preserve prices and all refund history. The new buyer may be new to the store.
