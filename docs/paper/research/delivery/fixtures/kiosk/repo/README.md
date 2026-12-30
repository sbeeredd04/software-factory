# Store kiosk

Use Python 3.11+ and run `python3 -m unittest` in this folder. The product lives in app.py.
Kiosk copies its initial mapping of SKUs to positive integer cents. Buyers and SKUs are
strings. A clerk can change prices for future sales by updating store.prices.

buy(buyer, basket) records a nonempty list of (sku, positive integer quantity) tuples.
Combine repeated SKUs. Unknown items or invalid quantities raise ValueError.
Return consecutive integers starting at 1. Failed sales consume no number.
refund(number, sku, qty) returns cents at the price booked on that receipt and reduces
the quantity kept by the buyer. Missing items, nonpositive quantities and returns above
the remaining quantity raise ValueError. Partial and complete returns leave the original
receipt accessible. balance(number) is its remaining value. spent(buyer) sums remaining
values by buyer or returns zero for an unknown buyer. total() sums all remaining values.
Unknown receipt numbers, including zero and negatives, raise KeyError.
All errors leave the store unchanged. Use exact integer arithmetic throughout.
