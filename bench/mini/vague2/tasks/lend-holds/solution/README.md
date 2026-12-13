# lenddesk

Loans, holds and late fines for the Wrenfield library lending desk. Pure Python, no
dependencies.

## Items and members

Every physical copy has its own barcode (`B001`). Copies of the same title share a title
code (`TIDE`). Items are books or DVDs.

Members are adults, children or staff. They can have this many items out at once:

| Member | Limit |
|--------|-------|
| adult  | 6     |
| child  | 4     |
| staff  | 10    |

## Loans

Books go out for 21 days and DVDs for 3. A loan can be renewed twice, but not once it is
overdue. The desk only lends and takes returns on days it is open.

## Opening hours

The desk opens Monday to Saturday and is closed on Sundays and on the dates in
`CLOSED_DATES` (bank holidays and the Christmas closure).

| Day | Hours |
|-----|-------|
| Mon, Tue, Thu | 09:00-18:00 |
| Wed | 09:00-20:00 |
| Fri | 09:00-17:00 |
| Sat | 10:00-13:00 |

## Late fines

Late fines are 0.25 a day after a 2-day grace period, capped at 5.00 per item. Children
pay half, rounded up to the cent. Staff pay no fines. Days late are calendar days,
closed days included.

## Command line

    python3 -m lenddesk due book 2027-03-01
    python3 -m lenddesk fine --due 2027-03-01 --returned 2027-03-09 --member child
    python3 -m lenddesk hours 2027-03-06

## Holds

`Desk.place_hold(card, code, today)` queues a member for a title whose copies are all
out. Holds are served first come, first served, and `Desk.holds(code)` lists the cards
waiting. A member cannot hold a title twice or hold one they already have. When a copy
comes back, `checkin` keeps it for the first member waiting and only they can borrow it.

## Tests

    python3 -m pytest
