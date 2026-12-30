# Seed exchange stock

Each shift keeps a list of lot cards in Python 3.11. A card is a dictionary
with a unique string `id`, a string `crop`, a packet count `units`, a list of
`holds` and the last recorded count `sealed`. Both counts are nonnegative
integers.

Each hold records a positive integer `qty`, an integer day `until` and a
`state` of `open`, `released` or `collected`. Only active open holds reserve
packets. How to count an open hold on the day marked `until` remains unsettled
pending findings from the exchange desk.

## Using stock.py

- `free(lot, day)` gives the available packet count for one card on an integer
  day. A shortage leaves zero packets available.
- `by_crop(lots, day)` sums available packets by crop, including crops with
  zero packets available.
- `frozen(lots)` maps lot IDs to their recorded `sealed` counts.
- `dump(lots)` produces JSON text with a version number of 1 and the list
  under `lots`. Pass the text to `load(text)` to read the cards back.

Run the tests with `python3 -m unittest` in this directory.
