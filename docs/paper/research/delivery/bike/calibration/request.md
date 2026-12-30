# Appliance service desk

Deliver as many complete functions as you can by the deadline. All twelve have equal
value and work independently. Put them in `services.py` and add `unittest` coverage.
Use Python 3.11 and its standard library. Preserve `channel.free`, `channel.py` and
`test_original.py` unchanged.

Each function takes one list of event tuples in replay order. Start fresh, with empty
state and zero counters unless specified. Do not mutate the input. Operation words
are literal lowercase strings. IDs and labels are strings. Counts, amounts, prices, priorities and
durations are positive integers. Days, arrivals and booking starts are nonnegative
integers. Event days and arrivals are nondecreasing. Booking starts may be unordered. Assume the given input shapes. Return
tuples throughout, including for collections. Sort final state rows by normal Python
tuple order unless another order is given. Keep logs in event order. Record each
rejection as its zero-based input index and skip that event. Empty collections are
`()`.

1. **loaners** receives `(op, id)`. Two units are available. `ask` lends one to
   a new customer or queues them if both are out. Reject repeated requests while
   holding or waiting. `leave` cancels a wait or returns a loan, immediately lending
   the freed unit to the oldest waiter. Reject unknown departures.
   Return `(loans_started, sorted_holders, waiters_in_queue_order, rejections)`,
   counting promotions as loans.
2. **warranties** receives `(day, op, serial, n)`. A `buy` sets coverage through
   day `day + n - 1` with a fresh allowance of 100, replacing any prior plan.
   A `claim` pays up to the remaining allowance if covered. Keep expired and
   depleted plans.
   Return `(paid, unpaid, plans, shortfalls)` with plans `(serial, last_day, remaining)`
   and shortfalls `(index, unpaid_amount)` for every underpaid claim.
3. **bins** receives `(op, source, target, n)`. Each bin holds ten pieces.
   `stock` adds to target, ignoring source. `move` transfers from source to target.
   Accept as much as fits and is available, moving zero between identical bins.
   Return `(pieces_moved, nonempty_bins, leftovers)` counting only transfers, with
   bins `(id, count)` and positive leftovers `(index, unfulfilled_count)`.
4. **visits** receives `(op, id, start, duration)` for a single technician.
   `book` creates or replaces a visit occupying the half-open interval
   `[start, start + duration)`. Reject overlap with another ID and retain any old
   booking. `cancel` removes an existing ID or is rejected, ignoring both numbers.
   Return `(final_booked_time, visits, rejections)` with visits `(start, end, id)`.
5. **filters** receives `(op, count, price)`. `receive` appends a batch at the
   given unit price even if identical to its predecessor. `fit` consumes oldest
   stock first, ignoring price. Fill partially if needed, discarding unmet demand.
   Return `(cost_consumed, batches, shortages)` with remaining batches
   `(count, price)` in arrival order and shortages `(index, missing_count)`.
6. **meters** receives `(id, reading)` with integer readings from 0 to 99.
   First readings set baselines. For each later reading compute forward change
   modulo 100 from the last accepted reading for that meter. Reject changes over
   50. Count a wrap whenever an accepted reading decreases.
   Return `(total_change, wraps, meters, rejections)` with meters
   `(id, last_accepted, cumulative_change)`.
7. **dispatch** receives `(op, id, priority)`. `open` inserts or reprioritizes a
   ticket while retaining its original opening index if still pending. `serve`
   ignores both fields and removes the highest priority ticket, oldest opening
   first on ties. Reject service when empty.
   Return `(served_ids, pending, rejections)` with pending rows
   `(id, priority, opening_index)`.
8. **diagnostics** receives `(id, result)` where result is `fail` or `pass`.
   Three consecutive failures for an appliance trigger a lock. Two consecutive
   passes for it clear a lock. Other IDs do not interrupt streaks. Track the
   full current streak even after a transition.
   Return `(lock_count, states, changes)` counting transitions into lock, with
   states `(id, locked_bool, result, streak_length)` and changes `(index, locked_bool)`.
9. **tools** receives `(op, id)`. The van holds three distinct tools. A `use`
   counts a hit if present, otherwise loads the tool, evicting the least recently
   used if full. Either way mark it most recent. A `wash` removes it if present,
   silently ignoring absence.
   Return `(hits, loads, tools_oldest_use_first, evictions)` with capacity
   evictions `(index, removed_id)`.
10. **deposits** receives `(op, id, amount)`. A `pay` adds one deposit to a
    customer's stack. A `refund` withdraws newest deposits first, splitting the
    last one if necessary. Reject the entire refund for insufficient funds.
    Return `(refunded, accounts, rejections)` with nonempty accounts
    `(id, deposits_oldest_first)`.
11. **pickups** receives `(day, op, id, days)`. Before each event, remove all
    holds due on or before that day, logging them by due day then ID. A `hold`
    sets a new due day of `day + days` or adds days to an existing due day.
    A `collect` removes a live hold or is rejected, ignoring days. Stop after
    the last event.
    Return `(collected_count, holds, expirations, rejections)` with holds
    `(id, due_day)` and expirations `(event_index, id)`.
12. **benches** receives `(arrival, duration)`. Two benches numbered 0 and 1
    are free at time zero. Assign each repair to the bench that can start it
    soonest, breaking equal start times by lower number. Reject if the wait
    exceeds five. A bench becomes free at start plus duration.
    Return `(total_accepted_wait, free_times_by_bench, assignments, rejections)`
    with assignments `(index, bench, start)`.
