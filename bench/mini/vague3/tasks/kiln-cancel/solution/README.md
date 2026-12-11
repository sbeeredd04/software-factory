# kilnlog

Kiln firings and shelf bookings for the Harbour Clay pottery studio. Standard library
only, Python 3.11 or later.

## Firings

A firing runs one kiln through a program of segments. Each segment ramps from the
current temperature to its target at its rate in degrees C per hour, then holds for its
hold time in minutes. The first segment starts at room temperature, 20 C. A segment may
also cool: a controlled cool brings the kiln down to its target at the given rate. The
end of a firing is its start plus the time of every segment, rounded up to the minute.

`kilnlog.firings.standard_firing` builds the studio's two programs:

- bisque: 80 C per hour to 600 C, then 150 C per hour to the cone, holding 10 minutes.
- glaze: 120 C per hour to 600 C, 180 C per hour to 100 C below the cone, 60 C per hour
  to the cone holding 15 minutes, then a controlled cool at 150 C per hour to 760 C.

Cone temperatures are in `kilnlog/cones.py`; cones 8 and hotter are high fire.

A kiln runs one firing at a time: a firing that overlaps another on the same kiln is
rejected with a ValueError. The big and the small kiln are independent.

## Bookings

Members book kiln space in half-shelves, and a kiln holds 12 half-shelves. Each member
may book up to 4 half-shelves per firing; several bookings in one firing add up.

Fees per half-shelf: bisque 3.75, glaze 5.25, plus 1.50 for a high-fire cone.
Percentages round half up to whole cents (`kilnlog.money.percent_of`).

Cancelling (`cancel_booking`, `kilnlog cancel`) refunds the whole fee up to 48 hours
before the firing starts and half of it after that; once the firing has started a booking
cannot be cancelled. A cancelled booking keeps its row with `cancelled` set to yes and
its refund, and its half-shelves can be booked again.

## Data

`kilnlog --data DIR` reads `firings.csv` (`id,kiln,kind,cone,start`) and `bookings.csv`
(`id,firing,member,half_shelves,fee,cancelled,refund`) from DIR (default `data/`).
Times are ISO, like 2026-05-04T09:00, and amounts are money, like 7.50.

## Command line

    python3 -m kilnlog [--data DIR] schedule
    python3 -m kilnlog [--data DIR] book FIRING MEMBER HALF_SHELVES
    python3 -m kilnlog [--data DIR] cancel BOOKING [--now 2026-05-01T12:00]
    python3 -m kilnlog [--data DIR] fee FIRING HALF_SHELVES

## Tests

    python3 -m pytest
