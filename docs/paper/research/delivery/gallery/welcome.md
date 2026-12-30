## Donations

Implement each name in `reports.py` as a pure function of one list of dicts. Leave inputs unchanged.
Keys are `day` (nonnegative int), `donor`, `fund` (nonempty strings) and `cents` (nonzero int).
Process by day, breaking ties by input order. A positive gift credits its donor-fund pair.
A negative entry requests a refund from that pair only, capped at its current balance.
Balances start at zero. Discard excess requests. Net amounts use actual refunds.
A match is a separate credit of one cent per positive cent on the first 500 positive cents
per donor per day across funds, allocated in event order. Refunds never affect matches.
Matches never enter balances. Active means positive final balance for that key. Include all observed
donors, funds, pairs or days in per-key reports unless filtered. Return lists of tuples
sorted ascending by tuple unless specified. Event lists follow processing order and preserve
duplicates. Break selection ties by smallest key. Empty lists are `[]`, empty counts and sums
are 0. All money and counts are ints.

- `gifts_net` returns the final total balance.
- `gifts_refunded` returns total cents actually refunded.
- `gifts_excess` lists events (day, donor, fund, discarded cents) with positive excess.
- `gifts_by_fund` lists (fund, net cents) per fund.
- `gifts_rank` lists (donor, net cents) for active donors by decreasing net then ascending donor.
- `gifts_split` lists (donor, number of positive final pair balances for that donor) for donors with at least two.
- `gifts_favorite` lists (donor, fund, balance) for each active donor's largest pair balance.
- `gifts_majority` lists (fund, donor) where that donor holds strictly more than half the fund balance.
- `gifts_closed` lists events (day, donor, fund) where a pair falls from positive to zero.
- `gifts_reopened` lists events (day, donor, fund) where a previously closed pair rises from zero.
- `gifts_milestones` lists (donor, first day donor net reaches or exceeds 1000 after any event) for donors that qualify.
- `gifts_circle` lists (day, count of donors with net at least 1000 at day end) per day.
- `gifts_flow` lists (day, signed change in total balance) per day.
- `gifts_best_day` returns the day with largest signed change in total balance, or -1 if empty.
- `gifts_records` lists events (day, new total balance) setting a strict high above zero and all previous totals.
- `gifts_frequency` lists (donor, number of distinct positive gift days) per donor.
- `gifts_streak` lists (donor, longest run of consecutive integer days with positive gifts) per donor, using 0 for no run.
- `gifts_gaps` lists (donor, largest day difference between consecutive distinct positive gift days) for donors with at least two such days.
- `gifts_returning` lists (day, number of donors giving positively both that day and the prior integer day) per day.
- `gifts_match` lists (fund, total match cents) per fund.
- `gifts_limit` lists (day, donor) for each donor-day exhausting the match allowance.
- `gifts_peak` lists (donor, fund, highest pair balance ever) per pair.
- `gifts_lifetimes` lists events (donor, fund, days from latest opening to closure) at each closure, counting a rise from zero as an opening.
- `gifts_reversed` lists (donor, gross positive cents) for donors who gave positively and finish at zero.
- `gifts_founders` lists (fund, donor) for each fund's first positive gift, omitting funds without one.
- `gifts_surplus` lists (day, donor, unmatched positive cents) for donor-days with positive unmatched amounts.

## Ticket queue

Implement each name in `reports.py` as a pure function of one list of dicts. Leave inputs unchanged.
Keys are `minute` (nonnegative int), `op`, `party` (string) and `size` (int).
Start empty. Process by minute, breaking ties by input order. A `join` appends a party of positive
size unless already waiting. A `leave` removes that party if waiting. A `boost` moves that party
to the front if waiting behind others. A `call` serves and removes the front party if any.
Calls use an empty party, all others a nonempty one. Non-joins use size zero. Ignore operations whose conditions
fail. A party may rejoin with a new size. Each successful join starts a separate wait, ending
at service, departure by leave, or the maximum input minute for those still waiting. Durations
are differences in minutes. Count parties once per wait unless stated. Include ignored events
when finding the final minute. Return lists of tuples sorted ascending by tuple unless specified.
Event lists follow processing order and preserve duplicates. Empty lists are `[]`, empty counts
and sums are 0. All numeric outputs are ints.

- `line_waiting` lists (party, size, wait duration) in final queue order.
- `line_served` lists service events (minute, party, size, wait duration).
- `line_left` lists successful leave events (minute, party, wait duration).
- `line_longest` lists (party, join minute, duration) for all waits tied for longest, in join order.
- `line_total` returns total wait duration across all waits.
- `line_person_minutes` returns total of wait duration times size across all waits.
- `line_counts` lists (party, joins, services, leaves) per party ever admitted to the queue, counting only successful operations.
- `line_rejoins` lists repeat join events (minute, party, minutes since last removal) for successful joins after service or leave.
- `line_ignored` lists ignored events (minute, op, party).
- `line_peak` returns (earliest minute, party count) at maximum queue length after any event, or (-1, 0) if never occupied.
- `line_crowd` returns (earliest minute, people count) at maximum waiting headcount after any event, or (-1, 0) if never occupied.
- `line_idle` lists (minute, count of calls on an empty queue) for minutes with such calls.
- `line_by_party` lists (party, total wait duration) per party ever admitted.
- `line_median` returns the lower median of served parties' wait durations, or -1 if none.
- `line_overtakes` lists successful boost events (minute, party, number of parties passed).
- `line_displaced` lists (party, times passed by a boost across all waits) for parties passed at least once.
- `line_promoted` lists service events (minute, party, number of successful boosts during this wait) for waits with successful boosts.
- `line_tail` returns number of people served after waits strictly longer than 10 minutes.
- `line_quick` returns number of parties served within 5 minutes inclusive.
- `line_hours` lists (minute // 60, parties served, people served) for hours with service.
- `line_periods` lists (start minute, end minute, peak waiting parties) for each stretch from empty-to-occupied until next empty or final minute, in start event order.
- `line_front` lists (party, total minutes at front) for all parties ever admitted, including zero.
- `line_unserved` lists (party, number of joins) for parties admitted at least once and never served, counting successful joins.
- `line_runs` returns the longest consecutive run of successful calls in the full event stream, broken even by ignored operations, or 0 if none.
- `line_losses` lists (join minute, people who left by leave) grouped by join minute for waits ending by leave.
- `line_turnover` lists (minute, people waiting at minute end) per observed event minute.

## Membership scans

Implement each name in `reports.py` as a pure function of one list of dicts. Leave inputs unchanged.
Keys are `minute` (nonnegative int), `card`, `room` (nonempty strings) and `op` (`in` or `out`).
Start empty. Process by minute, breaking ties by input order. An `in` from outside begins
a museum visit and a room stay. An `in` to a different room transfers the card, ending the
old stay and starting a new one within the visit. An `out` from the card's current room ends both stay and visit.
Ignore all other scans. For durations only, cut open stays and visits at the final minute
across all scans. Durations are differences in minutes. Count zero-length stays and visits.
Entry means the start of any stay, including transfers. Per-card and per-room reports include
only cards and rooms with entries. Return lists of tuples sorted ascending by tuple unless
specified. Event lists follow processing order and preserve duplicates. Break selection ties
by smallest key. Empty lists are `[]`, empty counts and sums are 0. All numeric outputs are ints.

- `visit_inside` lists (card, room, current stay duration) for cards still inside.
- `visit_ignored` lists ignored events (minute, card, room, op).
- `visit_moves` lists transfer events (minute, card, old room, new room).
- `visit_exits` lists successful out events (minute, card, visit duration).
- `visit_entries` lists (room, entry count, count of distinct cards entering) per room.
- `visit_dwell` lists (room, sum of stay durations) per room.
- `visit_favorite` lists (card, room) per card choosing the entered room with largest total duration for that card.
- `visit_minutes` lists (card, sum of visit durations) per card.
- `visit_longest` lists (card, room, start minute, duration) for stays tied for longest, in entry order.
- `visit_reach` lists (card, distinct rooms entered) per card, using an integer count.
- `visit_repeats` lists entry events (minute, card, room) on reentry to a room earlier entered in the same visit.
- `visit_routes` lists (card, visit start minute, tuple of room names in entry order) for every visit, in visit start order.
- `visit_links` lists (old room, new room, transfer count) for each observed directed transfer.
- `visit_returns` lists transfer events (minute, card, destination) completing a consecutive A-B-A room sequence within a visit, allowing overlaps.
- `visit_peak` returns (earliest minute, total cards inside) at maximum occupancy after any event, or (-1, 0) if never occupied.
- `visit_room_peaks` lists (room, highest occupancy after any event, first minute at that peak) per room.
- `visit_vacated` lists events (minute, room) where a transfer or exit empties a room.
- `visit_solo` lists (room, total minutes occupied by exactly one card) per room.
- `visit_open` lists (room, total minutes occupied by at least one card) per room.
- `visit_together` lists (smaller card, larger card, total minutes together in the same room) for distinct card pairs with positive shared time.
- `visit_regulars` lists (card, visit count) for cards with at least two visits.
- `visit_breaks` lists visit start events (minute, card, minutes since previous exit) for returning cards.
- `visit_hours` lists (minute // 60, count of distinct cards starting visits) for hours with visit starts.
- `visit_last` lists (room, card, minute) per room for its last entry in event order.
- `visit_first` lists (card, room, minute) per card for its first entry in event order.
- `visit_spread` lists (card, start minute, distinct room count) for each visit to at least three distinct rooms, in visit start order.
