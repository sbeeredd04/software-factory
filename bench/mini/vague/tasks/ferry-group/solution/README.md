# ferryfare

Fares, tickets and sailing times for the Marrow Isles ferry line. Pure Python, no
dependencies.

## Ports

| Code | Port |
|------|------|
| HAV | Havenmouth |
| GUL | Gull Rock |
| TAR | Tarn Quay |
| BRI | Brindle |
| OSP | Ospry Point |

## Fares

A single fare is a boarding charge of 2.00 plus 3.50 for each zone crossed.

- Adults pay the full fare.
- Children (2 to 11) get 50% off.
- Seniors (65 and over) get 30% off.
- Infants (under 2) ride free.

A party can hold at most 12 passengers.

A return trip adds a "return trip" line worth 80% of the passenger subtotal.

Modifiers apply in this order: passenger lines, then the return trip line, then one
discount taken from the running total.

Discounts never stack. When more than one discount applies, the quote shows only the
largest. The discounts are the islander card (10% off) and the group discount (15% off for
parties of six or more, not counting infants).

Money is kept in whole cents. Percentages round half up to the nearest cent.

## Sailings

`next_departure(origin, when)` returns the next sailing from a port as a `Departure`
with `origin`, `dest`, `depart` and `arrive` datetimes. A sailing that leaves at
exactly `when` still counts. Overnight sailings arrive on the next calendar day. Some
sailings run only on certain days (`mon-sat`, `sun`, `daily`), and no ferries run on
the dates in `CLOSED_DATES`.

## Command line

    python3 -m ferryfare quote HAV TAR --adult 2 --child 1 --return
    python3 -m ferryfare next HAV --at 2027-03-01T08:00
    python3 -m ferryfare ports

## Tests

    python3 -m pytest
