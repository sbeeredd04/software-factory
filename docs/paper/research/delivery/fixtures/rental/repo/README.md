# Equipment rentals

Use Python 3.11+ and run `python3 -m unittest` in this folder. All code lives in app.py.
A Shop copies an initial mapping of item names to positive daily rates in cents.
The caller can later update shop.rates for future bookings. Each item has one copy.
Day intervals include start and exclude end. Day zero is valid. Days are integers.

available and reserve reject unknown items, negative starts and empty or reversed
ranges with ValueError. reserve rejects any reused key and all overlaps on the
same item with ValueError. It returns the charge at the current rate.
cancel releases the item and returns True once, then False. A cancelled key
remains used. amount reads the booked price or zero after cancellation. total
sums the charges. Unknown keys in cancel and amount raise KeyError. Failed
operations leave the shop unchanged. All keys and item names are strings.
