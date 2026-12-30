# Parcel depot

Use Python 3.11+ and run `python3 -m unittest` in this folder. All code lives in app.py.
Depot copies two mappings keyed by van name, one of fixed positive weight capacities
and one of positive prices per weight unit. A caller can update depot.prices for
future loads. All quantities and cents are integers. Van names and parcel keys are strings.

load rejects nonpositive weight, insufficient space and any reused key with ValueError.
It returns the parcel's fee at the price in force when loaded. cancel releases the weight
and returns True once, then False. A cancelled key remains used. fee reads the booked fee
or zero after cancellation. total sums all fees. Unknown keys in fee and cancel raise
KeyError. free reports remaining capacity. manifest returns active keys in alphabetical
order. Unknown vans raise ValueError. Failed operations leave the depot unchanged.
