# bakebook

Pickup orders, prices and deposits for the Saltmarsh Bakery. Pure Python, no
dependencies.

## Menu

| Code | Item | Price | Notice |
|------|------|-------|--------|
| SOUR | Sourdough loaf | 6.50 | 1 day |
| RYE  | Rye loaf | 5.80 | 1 day |
| BAGU | Baguette | 3.20 | same day |
| CROI | Croissant | 2.80 | 1 day |
| PAIN | Pain au chocolat | 3.10 | 1 day |
| CAKE | Celebration cake | 42.00 | 3 days |

## Orders

An order is picked up on a day the shop is open. The shop is closed on Mondays and on
the dates in `CLOSED_DATES`. An order needs the longest notice of any item in it, and
it must fit in the oven: each day has 60 slots, and every item takes the number of
slots set in `MENU` (a cake takes 6).

Orders are `open` until they are collected or cancelled. `OrderBook.cancel(order_id,
today)` refunds the whole deposit when the order is cancelled at least 2 days before
pickup, and nothing after that. Cancelled orders free their oven slots and leave the
bake list.

## Prices

Each item gets one bill line. Buy 12 or more of one item and that item gets 10% off,
shown as its own line.

Orders over 50.00 take a 20% deposit when they are placed; the rest is paid at pickup.
The bill shows the deposit and the balance due at pickup.

Money is kept in whole cents. Percentages round half up to the nearest cent.

## Command line

    python3 -m bakebook menu
    python3 -m bakebook price CROI=12 SOUR=2
    python3 -m bakebook open 2027-03-06

## Tests

    python3 -m pytest
