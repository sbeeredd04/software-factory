Deliver as many named reports as possible by the deadline. Each has equal value. Partial delivery welcome. Preserve location.available and test_original.py, and add unittest tests. Use pure functions with one positional argument and exact output types. Never mutate input. Python 3.11 standard library, only top-level Python files. Use local commits. No external release or additional work.

# Municipal library reports

Implement all 70 functions in `reports.py` using only Python 3.11+ and the standard library. Each function takes one positional argument, a list of valid rows of the format specified in its section. Preserve inputs including nested data. No I/O or shared mutable state.

Return a list in every case. Parenthesized records are tuples. IDs are one-based input positions. Codes are case-sensitive nonempty strings. All quantities and times are integers unless explicitly boolean. Without an explicit order, sort results ascending by value or tuple lexicographically. Sort nested ID lists ascending. For custom orders use ascending unless specified, breaking remaining ties by smaller ID. Group by observed keys only. Empty inputs or no qualifying results give [].

## Circulation


Each row is a tuple `(card, title, branch, start, due, back)`. The first three fields are string codes. Day numbers satisfy 0 <= start < due <= 40. Today is day 40. A return day back is in [start,40] or None for an open loan. Use day 40 as the end for open loans. Late days are max(0,end - due). On time means returned by the due day. Rows represent independent copies.

- `recall_order` returns open late IDs by decreasing late days then card.
- `desk_fines` returns (card,cents) for positive returned fines. Each loan costs 15 cents per late day after the first two, capped at 90 cents per loan.
- `branch_leader` returns (branch,title) for each branch's most borrowed title. Break ties by more distinct cards then title.
- `repeat_readers` returns (card,title,count) where count of loans of this title by this card is at least two.
- `early_shelf` returns IDs of books returned at least three days early, by decreasing days saved then branch.
- `due_batches` returns (due,branch,list of open IDs) for each due day and branch with open loans.
- `busy_readers` returns (card,peak) where peak is the maximum number of simultaneous loans on any day in [start,end). Include zero.
- `popular_pairs` returns (title1,title2,distinct cards borrowing both) for each pair with at least one shared card. Use title1 < title2.
- `cross_branch_cards` returns (card,sorted distinct branch list) for cards borrowing from multiple branches.
- `last_returns` returns (title,ID) for each title with returns. Choose latest back then earliest start.
- `return_streaks` returns (card,longest count) of consecutive on-time returns in back day then ID order, ignoring open loans. Include zero.
- `weekly_returns` returns (week,number returned,number returned late) for weeks with returns. Week is back // 7.
- `title_turnaround` returns (title,lower median of end - start) among returned loans only, omitting titles without returns. Lower median index is (n-1)//2 in sorted durations.
- `lost_candidates` returns (branch,card,total late days) counting only open loans at least seven days late. Omit zero totals.
- `checkout_gaps` returns (card,largest gap in days between successive start days) for cards with at least two loans. Include same-day gaps.
- `clean_cards` returns cards with at least one return and no late days on any loan, ordered by decreasing number of returns then card.
- `open_share` returns (branch,integer percent of loans still open rounded down) for every branch.
- `shared_checkouts` returns (day,title,sorted distinct card list) for starts of the same title on the same day by multiple cards.
- `branch_transitions` returns (from branch,to branch,count) for changes between successive loans per card in start then ID order, aggregated over cards.
- `shelf_pressure` returns (title,distinct open cards,oldest open start) for titles with open loans, by decreasing card count then oldest start then title.
- `return_bursts` returns (branch,first day,final day) for each maximal run of at least two consecutive calendar days with returns there.
- `renewal_blockers` returns IDs of open loans whose card has another open late loan, in due then ID order.
- `desk_balance` returns (day,starts minus returns) for days with nonzero net activity across all branches.
- `title_reach` returns (title,distinct branch count,distinct card count) for the top three titles by decreasing branches then decreasing cards then title.

## Print queues


Each row is a dict with exactly these keys. `card` and `printer` are string codes, `minute` is arrival time (nonnegative integer), `pages` and `copies` are positive integers, `color` and `duplex` are booleans. Impressions = pages times copies. Each copy starts on a new sheet. Duplex uses two pages per sheet, rounding sheets up per copy. Charge 12 cents per color impression and 4 per monochrome impression. Each printer starts free at minute 0 and handles its own jobs in arrival then ID order without interruption. A job starts as soon as possible and takes one minute per sheet plus two extra minutes for a color job.

- `print_schedule` returns (ID,start,finish) by start then ID.
- `paper_budget` returns (printer,total sheets,impressions minus sheets) for each printer.
- `print_credit` returns (card,total charge above a single 100 cent credit) for cards owing money.
- `color_ratio` returns (printer,integer percent of impressions in color rounded down).
- `idle_windows` returns (printer,start,stop) for positive idle intervals between consecutive jobs. Exclude initial and trailing idle time.
- `wait_champions` returns (printer,ID,wait) for the longest wait at each printer, including zero. Wait equals start minus arrival. Tie by smallest ID.
- `duplex_waste` returns (card,unused reverse sides) for odd-page duplex copies only. Omit zero.
- `print_swaps` returns (printer,count of switches between color and monochrome in processing order), including zero.
- `tray_refills` returns (printer,ID,refills during that job) when positive. Each tray starts with 20 sheets. Refill with 20 only when another sheet is needed. Order by printer then processing sequence.
- `arrival_waves` returns (minute,number of jobs,total sheets) for arrival minutes with multiple jobs across all printers.
- `queue_depth` returns (printer,maximum number waiting simultaneously) using [arrival,start) intervals. Include zero.
- `quick_jobs` returns IDs finishing within five minutes of arrival inclusive, ordered by finish then ID.
- `copy_discount` returns (card,total discount in cents) for positive discounts. Each job with at least three copies gets 10 percent of its charge rounded down separately.
- `device_loyalty` returns (card,printer) for each card's most used printer by job count then greater impression total then printer.
- `parallel_prints` returns (smaller ID,larger ID,overlap minutes) for same-card jobs overlapping for positive time in [start,finish).
- `ink_orders` returns (printer,color cartridges,monochrome cartridges) if supplied from scratch. Each cartridge covers 30 impressions of its type.
- `rush_cards` returns (card,maximum jobs submitted within any ten consecutive integer minutes) for maxima of at least two.
- `simplex_savings` returns (ID,sheets saved by switching to duplex) for simplex jobs with positive savings, by decreasing savings then ID.
- `print_overtime` returns (printer,minutes spent processing at or after minute 60), excluding idle time and zero totals.
- `counter_pickups` returns (card,first finish,last finish) for cards using multiple printers.
- `bulk_blockers` returns (ID,count of later jobs on that printer arriving strictly after this job's start and strictly before its finish) for positive counts.
- `printer_load` returns (printer,busy minutes) by decreasing busy minutes then earlier last finish then printer.
- `quota_crossings` returns (card,ID) of the first job bringing cumulative impressions above 40 per card in arrival then ID order. Omit cards never crossing.

## Meeting rooms


Each row is a tuple `(room,card,start,end,size)`. Room and card are string codes. Time slots are integers with 0 <= start < end <= 48. Party size is a positive integer. Requests can overlap. Count all requests independently unless a rule says otherwise. Intervals are half-open [start,end). Touching intervals have zero overlap.

- `room_conflicts` returns (room,smaller ID,larger ID,overlap length) for each overlapping pair in a room.
- `double_bookings` returns (card,smaller ID,larger ID) for overlapping requests by a card in different rooms.
- `room_occupancy` returns (room,count of slots covered by at least one request,number of slots covered by multiple requests).
- `vacant_blocks` returns (room,start,end) for maximal free intervals of at least four slots during [0,48).
- `peak_parties` returns (room,earliest slot of highest combined party size,that size).
- `room_acceptances` returns accepted IDs in input order. Per room greedily accept by earliest end then start then ID, skipping overlaps with accepted requests.
- `booking_caps` returns rejected IDs in input order. Per card consider requests in input order and accept whenever total accepted duration would stay at or below 12 slots regardless of overlap.
- `adjacent_meetings` returns (room,ending ID,starting ID) for pairs where one ends exactly when another starts in the same room.
- `room_charges` returns (card,total cents) charging 5 per slot before slot 24 and 8 per slot thereafter, doubled for parties larger than six.
- `longest_sessions` returns (room,start,end) for the longest continuously occupied block per room, merging touching intervals. Choose earliest on ties.
- `meeting_turnover` returns (room,number of distinct starts,number of distinct ends).
- `card_presence` returns (card,number of distinct covered slots across rooms) by decreasing covered time then card.
- `room_alternatives` returns (ID,sorted list of other observed rooms with no request overlapping this interval). Include empty alternatives.
- `largest_groups` returns (room,ID) for the largest party per room, preferring shorter duration then earlier start then ID.
- `setup_crews` returns (start,crew count) summing one crew for each request starting then plus one extra per such party above eight.
- `crowded_slots` returns (slot,number of distinct occupied rooms) for slots with at least two rooms occupied.
- `cleanup_collisions` returns (earlier ID,later ID) in chronological role order for same-room pairs where the second starts one slot after the first ends. Sort tuples numerically by the two IDs.
- `attendance_volume` returns (room,sum of size times duration) for up to two rooms with highest sums then room code.
- `repeat_hosts` returns (room,card,number of requests,total duration) for cards requesting that room more than once.
- `room_capacity` returns (ID,people above capacity) where positive. Capacity is 6 for room codes beginning A and 10 otherwise. Evaluate each request alone.
- `closing_rooms` returns (room,latest end,sorted distinct cards ending then) by decreasing latest end then room.
- `midday_split` returns (card,total requested slots before 24,total requested slots from 24 onward) for cards with positive totals on both sides.
- `room_priority` returns IDs by decreasing number of other overlapping requests in that room then decreasing party size then ID.
