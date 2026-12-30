## Sales and delivery

Implement each named function in `reports.py`. Each takes a list of events from its group.
Replay from empty state. The first field of each event is the quoted action string.
IDs and numeric inputs are positive integers except for positions, which can be zero.
All money inputs are positive integer cents. Parenthesized rows are tuples.
Use zero-based input positions for `i`, including ignored events. Day starts at zero.
Ignore operations with missing targets or unmet conditions. Each report is a list
sorted lexicographically ascending unless marked chronological (input order,
then ascending ID within an event), ranked (specified order), or scalar (integer).
Include duplicates. State lists cover every registered ID, including zero values,
unless filtered. Group totals include only keys contributing a row, even at zero.
Empty lists give `[]`, scalar sums and maxima default to zero.

### Sales quotes

`("offer", q, buyer, copies, price, life)` registers quote q at price per copy,
expiring on day + life. A new offer replaces any previous version, even after
expiry or withdrawal. Taken quotes are final and reject all operations.
`("tick",)` advances one day, expiring quotes due then. Only open quotes can
be taken by `("take", q)` or withdrawn by `("drop", q)`. Value is copies times
price. All state rows use the latest valid offer.

- `quote_status` gives (q, code) with open 1, taken 2, dropped 3, expired 4.
- `quote_versions` gives (q, count of valid offers).
- `quote_open` gives (q, buyer, copies, value) for open quotes.
- `quote_due` gives (days left, q) for open quotes.
- `quote_next` gives open q IDs expiring on the next tick.
- `quote_pipeline` gives (buyer, total open value) for buyers with open quotes.
- `quote_choices` gives (buyer, cheapest open q by value, then lowest q) for buyers with open quotes.
- `quote_revisions` gives chronological (i, q, new value minus previous value) for replacements.
- `quote_swaps` gives chronological (i, q, old buyer, new buyer) for replacements changing buyer.
- `quote_sales` gives chronological (i, q, buyer, value) for successful takes.
- `quote_wait` gives (q, days from latest offer to take) for taken quotes.
- `quote_booked` gives (buyer, total taken copies, total taken value) for buyers with takes.
- `quote_income` gives scalar total taken value.
- `quote_lapses` gives chronological (day, q, value) for expirations.
- `quote_lost` gives scalar total value at drop or expiry, including superseded versions.
- `quote_reopened` gives chronological (i, q) for offers after drop or expiry.
- `quote_ignored` gives positions of ignored events.
- `quote_curve` gives chronological total open value after every event.
- `quote_peak` gives scalar maximum simultaneous open value.
- `quote_rank` gives ranked open q IDs by descending value, then soonest expiry, then lowest q.

### Subscriptions

`("start", s, copies, price)` creates a new active subscription with zero credit,
ignoring duplicate starts. Price is per copy. `("pay", s, amount)` adds credit.
`("pause", s)` and `("resume", s)` set paused or active status.
`("plan", s, copies, price)` queues a replacement plan, overwriting any pending one.
`("issue",)` increments the issue number from zero. Each active subscription
first installs and clears any queued plan, then buys all copies if credit
covers the full cost. Otherwise record a miss and deduct nothing. Paused
subscriptions skip the issue entirely and keep any queued plan. A miss streak
counts misses since the last shipment, skipping pauses.

- `sub_active` gives active s IDs.
- `sub_paused` gives paused s IDs.
- `sub_credit` gives (s, remaining credit).
- `sub_plans` gives (s, installed copies, installed price).
- `sub_queue` gives (s, pending copies, pending price) where queued.
- `sub_changes` gives chronological (issue, s, new cost minus previous cost) for installed replacements.
- `sub_paid` gives (s, total payments).
- `sub_ship` gives chronological (issue, s, copies, cost) for shipments.
- `sub_short` gives chronological (issue, s, additional credit needed) for misses.
- `sub_run` gives (issue, total copies shipped, revenue) for every issue including empty ones.
- `sub_sales` gives (s, total copies shipped, total spent).
- `sub_revenue` gives scalar total spent.
- `sub_skips` gives (s, count of issues while paused).
- `sub_misses` gives (s, total misses).
- `sub_streak` gives (s, current miss streak).
- `sub_worst` gives scalar longest miss streak ever for one subscription.
- `sub_last` gives (s, last shipment issue or zero).
- `sub_topup` gives (s, positive shortfall) for active subscriptions that would miss the next issue.
- `sub_forecast` gives scalar copies that would ship next issue with no intervening events.
- `sub_rank` gives ranked s IDs by descending total spent, then descending copies shipped, then lowest s.

### Discounts

`("set", d, threshold, percent, cap, uses)` registers or replaces a discount
with a fresh quota. `("buy", buyer, gross)` always creates a sale identified by
its input position. Consider current discounts with uses left and gross at
least threshold. Savings are the smaller of cap and gross times percent
divided by 100 rounded down (percent is 1 through 100). Choose the largest
positive savings, breaking ties by lowest d, and spend one use. Use d = 0
for no discount. Net is gross minus savings. `("refund", sale)` voids a prior
unrefunded sale, restoring a use only if its exact discount version is
still current. Live sales exclude refunds. Histories include refunded sales.

- `deal_terms` gives (d, threshold, percent, cap) for current discounts.
- `deal_quota` gives (d, remaining uses).
- `deal_empty` gives d IDs with no uses left.
- `deal_history` gives chronological (sale, buyer, d, savings, net) for all purchases.
- `deal_ties` gives chronological (sale, winning d, count tied for best) for positive ties.
- `deal_caps` gives sale positions where winning savings were strictly reduced by the cap.
- `deal_plain` gives live sale positions with no discount.
- `deal_live` gives (sale, buyer, net) for live sales.
- `deal_returns` gives chronological (i, sale, net) for successful refunds.
- `deal_restored` gives chronological (i, d) for restored uses.
- `deal_stale` gives chronological (i, d) for successful refunds of replaced discounts.
- `deal_invalid` gives positions of ignored refunds.
- `deal_buyers` gives (buyer, total gross, total savings, total net) across live sales by buyer.
- `deal_codes` gives (d, live sale count, live savings) for each registered d across all versions.
- `deal_revenue` gives scalar live net total.
- `deal_saved` gives scalar live savings total.
- `deal_refunded` gives scalar sum of net refunds.
- `deal_curve` gives chronological live net total after every event.
- `deal_best` gives ranked live sale positions by descending savings, then descending gross, then lowest position.
- `deal_repeat` gives buyers with at least two live purchases using the same nonzero d across any versions.

### Courier allocation

`("add", c, capacity)` registers an empty courier. `("job", j, weight, priority)`
registers a waiting job. Ignore duplicate IDs within each kind for the whole run.
`("finish", j)` completes a riding job. `("cancel", j)` cancels a waiting or
riding job. Both release any assigned capacity. After each event repeatedly
assign the highest priority waiting job that fits, breaking ties by earliest
arrival. Choose the courier with least free capacity that can carry it, then
lowest c. Never move assigned jobs. Wait and duration use differences in
input positions. End of input for waiting jobs is position len(events).

- `ride_capacity` gives (c, capacity, free capacity).
- `ride_load` gives (c, current riding count, current load by weight).
- `ride_status` gives (j, code) with waiting 1, riding 2, finished 3, cancelled 4.
- `ride_waiting` gives ranked waiting j IDs by descending priority, then earliest arrival.
- `ride_board` gives (c, j) for riding jobs.
- `ride_assign` gives (i, j, c) in assignment order.
- `ride_fit` gives (i, j, c, free capacity just after placement) in assignment order.
- `ride_wait` gives (j, wait to assignment, cancellation before assignment or end of input).
- `ride_delays` gives j IDs assigned after arrival.
- `ride_longest` gives scalar maximum wait among all jobs.
- `ride_finishes` gives chronological (i, j, c, duration since assignment) for completed jobs.
- `ride_drops` gives chronological (i, j, c or zero if waiting) for cancellations.
- `ride_ignored` gives positions of ignored events.
- `ride_work` gives (c, count assigned, total weight assigned) including cancellations.
- `ride_done` gives (c, finished count, total finished weight).
- `ride_peaks` gives (c, maximum simultaneous load by weight).
- `ride_idle` gives c IDs currently carrying nothing.
- `ride_large` gives waiting j IDs heavier than every registered capacity, including all if no couriers.
- `ride_backlog` gives chronological total waiting weight after every event and its assignments.
- `ride_rank` gives ranked c IDs by descending finished weight, then descending finished count, then lowest c.

### Returns

`("sale", o, units, total)` registers an order once. `("ask", r, o, n)` registers
a pending request with new ID r if n units are available. Failed attempts
leave the ID reusable. Pending and approved units are unavailable.
`("deny", r)` releases a pending request's units. `("ok", r)` approves a
pending request, adding its refund value to the order's debt. Both decisions
are final. After k units approved in total, cumulative refund value equals
floor(total times k divided by units). Each approval's value is the increase
in that figure. `("send", o, amount)` pays up to the debt, discarding any
excess. Ignore sends with no debt.

- `return_stock` gives (o, available units, pending units, approved units).
- `return_state` gives (r, o, n, code) with pending 1, approved 2, denied 3.
- `return_pending` gives ranked pending r IDs by earliest registration.
- `return_exhausted` gives o IDs with no units available.
- `return_closed` gives fully approved o IDs with zero debt.
- `return_ignored` gives positions of ignored events.
- `return_denied` gives chronological (i, r, released units) for denials.
- `return_approved` gives chronological (i, r, o, refund value of this approval).
- `return_lag` gives (r, decision position minus registration position) for decided requests.
- `return_value` gives (o, cumulative approved refund value, total paid, debt).
- `return_sends` gives chronological (i, o, actual payment, debt remaining) for valid sends.
- `return_excess` gives chronological (i, discarded excess) for valid sends with positive excess.
- `return_unpaid` gives (o, debt) for orders with debt.
- `return_paid` gives scalar total actually paid.
- `return_due` gives scalar total debt.
- `return_risk` gives (o, additional debt if all pending requests were approved) for orders with pending units.
- `return_net` gives (o, order total minus approved refund value).
- `return_curve` gives chronological total debt after each event.
- `return_peak` gives scalar maximum total debt.
- `return_rank` gives ranked o IDs with debt by descending debt, then lowest o.

### Loyalty points

`("earn", a, points, life)` creates a lot identified by input position, expiring
on day + life. `("tick",)` advances one day, removing all points due then.
`("redeem", a, points)` spends points. `("move", a, b, points)` transfers
points to another account, keeping original lot IDs and expiries. Combine
pieces of the same lot held by one account. Both operations require sufficient
balance and consume earliest expiry first, then lowest lot ID. Ignore
self-transfers. Accounts register only on earning or receiving points.

- `point_balance` gives (a, balance).
- `point_lots` gives (a, expiry day, lot, remaining points) for positive holdings.
- `point_expiry` gives (expiry day, total points still due) across positive holdings.
- `point_next` gives (a, points expiring next tick) for positive amounts.
- `point_earned` gives (a, total earned directly).
- `point_spent` gives (a, total redeemed).
- `point_flow` gives (a, total transferred in, total transferred out).
- `point_expired` gives (a, total expired while held).
- `point_loss` gives chronological (day, a, amount) for each account losing points on a tick.
- `point_moves` gives chronological (i, sender, recipient, amount) for successful transfers.
- `point_cost` gives (i, lot, amount) in consumption order for successful redemptions only.
- `point_split` gives positions of successful redemptions or transfers drawing from multiple lots.
- `point_ignored` gives positions of ignored events.
- `point_empty` gives registered a IDs with zero balance.
- `point_shared` gives lot IDs now held by multiple accounts.
- `point_left` gives (lot, remaining points across accounts) for every original lot including zero.
- `point_total` gives scalar total balance.
- `point_curve` gives chronological total balance after each event.
- `point_peak` gives scalar highest total balance.
- `point_rank` gives ranked a IDs by descending balance, then descending total redeemed, then lowest a.
