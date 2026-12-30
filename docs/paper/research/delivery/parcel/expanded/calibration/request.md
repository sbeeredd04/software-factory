Build as many of the reports below as you can in the time available. Each
independent report has the same value. Pick any order. Use pure Python 3.11
standard library functions, exact tuple types and no input mutation. Preserve
existing code and tests. Add unittest coverage. Commit working batches early
so they survive interruption. Only completed work in local Git counts.

## Print production lines

Each function in `services.py` takes one positional list of event tuples
`(press, action, n)`. Press labels in order are `"a"`, `"b"`, `"c"`, `"d"`.
Actions A, B and C are uppercase one-character strings. Each n is an integer
from 1 through 9. Interpret each report independently, ignoring unused fields.
Replay in input order. Indices start at zero. Start with empty collections
and zero counts unless specified. Return tuples for the result and every nested
sequence, including empty ones. Preserve duplicates unless a rule removes them.

1. `line_ink` Each press starts with zero sheets. A adds n up to 12, discarding any excess. B takes up to n. C empties that press into discard. Return (sheets taken, discarded, balances for all four presses in label order).

2. `line_plates` A loads a plate numbered n onto that press's stack. B unloads one if available. C swaps the top two on that press if possible. Return (unloaded plate numbers in exit order, final tops per press in label order using zero for empty).

3. `line_rewind` Keep one global print history. A appends the press label n times. B removes up to n trailing labels. C removes every occurrence of its press. Return (remaining sequence, greatest length ever reached, number removed by C).

4. `line_queue` A enqueues the press once unless already waiting. B serves up to n presses from the front regardless of label. C moves its press to the front only if waiting. Return (service sequence, final queue, ignored duplicate arrivals).

5. `line_stock` Use one shared roll with 10 units. A requests n and consumes it only if fully available. B adds n. C sets stock to n. Return (indices of rejected requests, final stock, lowest stock including the start).

6. `line_lock` A on an unlocked press locks it through index i+n inclusive, where i is this event's index. Ignore A during the lock. B attempts one print. C unlocks immediately. Return (indices of blocked prints, total n on successful prints).

7. `line_batch` Keep a partial batch per press. A adds n, immediately sealing every complete batch of eight. B seals that press's nonempty remainder. C discards its remainder. Return (sealed sizes in order, units discarded, units still open).

8. `line_proof` For each press A opens or replaces a proof numbered n. B approves and closes its current proof only on matching n. C cancels its proof. Return (approved opening indices in approval order, failed B count, sorted indices of still open proofs).

9. `line_recent` Maintain a shared cache of two presses, newest first. A and B access a press, promoting hits and inserting misses with oldest eviction if full. C invalidates its press. Return (hit count, evicted labels in order excluding invalidations, cache).

10. `line_duplex` A queues n front sheets for the press. B pairs up to n of its oldest fronts one for one, losing unmatched backs. C clears that press's waiting fronts. Return (pairs made, lost backs, sum over pairs of back index minus front index).

11. `line_transfer` A credits n to its press. B moves up to n from that press to its cyclic successor in label order. C swaps those two balances. Return (amount moved by B, final balances in label order).

12. `line_alarm` For each press two consecutive readings of at least six in its own subsequence trip an alarm. It stays active until that press reads two or less. Use n for every reading. Return (trip indices in order, sorted active labels at end).

13. `line_wheel` Arrange the four presses in label order. A rotates this list left n places with wraparound. B reverses the first min(n,4) places. C records the current first label then moves it to last. Return (recorded labels in order, final arrangement).

14. `line_quota` Start each press at zero use. For A accept n only if cumulative use at that press would stay at most 10. B refunds up to n of its use. C resets all use. Return (accepted A indices in order, denied units, greatest simultaneous total use).

15. `line_shift` A starts work on that press only if idle. B ends its open shift, if any. C closes all open shifts. Duration equals closing index minus opening index. Return (total closed duration, longest closed duration, sorted labels still working).

16. `line_steady` Find the longest contiguous block whose readings n span at most two, earliest start on ties. Return (start, length, sum of readings), or (-1,0,0).

17. `line_cover` Find the shortest contiguous block containing every press seen anywhere in the input. Break ties by greatest sum of n then earliest start. Return (start, length, sum), or (-1,0,0).

18. `line_echo` For each press consider gaps in global indices between successive appearances. Return (minimum gap, sorted labels achieving that gap once or more, count of gaps equal to minimum), or (0,(),0).

19. `line_runs` Group adjacent events with the same press. Return (sequence of (label, sum of n) per group, length in events of longest group, count of singleton groups).

20. `line_peaks` Collapse consecutive equal readings n into plateaus. Count a plateau as a peak only when both neighboring plateaus exist and are lower. Return (first indices of peaks in order, combined sum of all readings on peaks).

21. `line_bind` Process every event as a job of size n. Place it in the earliest opened binder with enough room or open another. Each holds 12. Return (binder index per event, free capacities in opening order).

22. `line_dry` Treat each event at i as using one drying slot from i through i+n-1. Return (maximum simultaneous usage, first tick reaching maximum, number of ticks reaching maximum), or (0,-1,0). Include time after last arrival.

23. `line_profit` A contributes n, B contributes -n, C contributes zero. Choose a nonempty contiguous block with highest total, breaking ties by shortest length then earliest start. Return (total, start, length), or (0,-1,0) on empty input.

24. `line_stairs` Choose a longest subsequence of strictly increasing readings n. Prefer the lexicographically smallest tuple of original indices. Return (indices, corresponding readings).

25. `line_switches` Consider adjacent events with different labels as directed transitions. Return (all most frequent ordered label pairs sorted lexicographically, their common frequency, number of distinct transitions). Use zero frequency if none.

26. `line_pair` Scan events in order. Pair each event with the earliest still unpaired prior event on a different press whose reading sums with this one to ten, if any. Return (index pairs in formation order with earlier index first, unpaired indices in order).

27. `line_split` Split the events into two nonempty consecutive parts minimizing the absolute difference of their sums of n. Return (all optimal right-part starting indices ascending, absolute difference), or ((),0) if impossible.

28. `line_schedule` Every event i offers a job starting at i and finishing at i+n. Consider jobs in order of finish then input index, accepting if start is at least the last accepted finish. Return (accepted indices in order, total accepted duration).

29. `line_rank` Rank observed presses by descending lower median reading n, then descending event count, then ascending label. Lower median is sorted element at index (count-1)//2. Return (ranked labels, medians in matching order).

30. `line_spoil` Find all contiguous blocks where A and B have equal sums of n and each occurs at least once. C can appear freely. Return (number of such blocks, greatest length, earliest start among longest), or (0,0,-1).

## Print room costs

In services.py each function takes one list of print jobs in arrival order. A job
is (stock, pages, copies, ink), integers in 1..5, 1..20, 1..9, 0..3 respectively.
Its volume V is pages times copies. Its base price B is V times (stock + ink).
All indices start at zero. Return tuples, including for sequences within a result.
Use zero for empty totals, counts and maxima, () for empty sequences and -1 for
missing indices or winners. Keep duplicates. Break ties by earliest index or lowest
stock number unless specified. Each operation stands alone.

1. `rate_duplex` uses ceil(pages/2) sheets per copy. Return (total sheets, total
   blank sides, sum of each job's sheets times its stock).
2. `rate_plates` charges 9 per distinct (stock, ink) combination plus 2 per
   subsequent job using a previously seen combination. Return (setup cost,
   indices charged 9 in arrival order).
3. `rate_progressive` prices each job's first 12 impressions at 5 each, next 28
   at 3 each and remainder at 1 each. Use V as impressions. Return (total cost,
   number of jobs reaching the third band, largest single job cost).
4. `rate_coupons` gives a shared credit of 70 against base prices in arrival
   order. Apply as much credit as possible to each. Return (remaining credit,
   tuple of amounts payable per job).
5. `rate_rebate` totals B separately by stock. Stocks with total at least 120
   receive floor(total/8) back. Return (combined refund, sorted eligible stocks).
6. `rate_switch` charges 4 per stock change and twice the absolute ink difference
   between successive jobs. Return (sum of transition costs, destination index
   of most expensive transition, its cost). Include zero-cost transitions.
7. `rate_gallery` selects three consecutive jobs with largest sum B. Return
   (start index, sum, distinct ink count in selection). Require all three.
8. `rate_proofs` prints one copy free per job with ink above zero. Return
   (total base price after removing those copies, free pages by ink level as
   four totals ordered 0 through 3). Include zero totals.
9. `rate_median` finds the lower median of base prices, using the lower middle
   element for even lengths. Return (median, count strictly above, sum of absolute
   deviations from median). Empty median is zero.
10. `rate_booklets` pads each copy to the next multiple of four pages, leaving
    exact multiples unchanged. Return (added page count, number of affected
    copies, indices with at least ten added pages across their copies in input order).
11. `rate_batches` groups consecutive jobs of identical stock into maximal runs.
    Return (tuple of total V per run in order, combined fees of 6 per run plus
    1 per started 25 impressions in that run).
12. `rate_break_even` compares paying B with paying 22 + 2V per job. Choose
    the cheaper method independently. Return (total chosen price, indices choosing
    the second method strictly in input order, tie count). Use B for ties.
13. `rate_trays` assigns each job to whichever of two trays has lower accumulated
    V, preferring tray zero on ties. Return (final volume on tray zero, final
    volume on tray one, tray numbers in assignment order).
14. `rate_loss` wastes one sheet per started 15 impressions of each job plus one
    additional sheet per job with ink 3. Return (total waste, sum of waste times
    stock, maximum waste on any job).
15. `rate_discount` discounts every third job in arrival order within each stock
    by floor(B/4). Return (discounted job indices in input order, total discount).
16. `rate_catalog` ranks observed stocks by decreasing combined V, then increasing
    stock number. Return (ranked stock numbers, combined V of top two stocks or
    all available if fewer).
17. `rate_budget` buys the longest prefix costing at most 250 in base prices.
    Return (jobs bought, unspent budget, first excluded index).
18. `rate_overrun` compares each job's V to the previous job's V. Return
    (sum of positive increases, indices with V at least double the previous V
    in input order). Ignore the first job.
19. `rate_quotes` ranks jobs by increasing unit price B/V, then decreasing V,
    then index. Return (first four available indices in rank order, sum B for
    those jobs).
20. `rate_repeat` treats exact duplicate jobs beyond the first occurrence as
    reprints costing only V. Return (total price including first occurrences at
    B, reprint count, total savings).
21. `rate_rush` adds ceil(B/5) to jobs of at most two copies and at most
    eight pages. Return (surcharges per job in arrival order including zeros,
    total price including surcharges).
22. `rate_cartons` packs whole jobs in order into one open carton of capacity
    90 impressions. Start another if the next job would overflow. Jobs over 90
    occupy a carton alone. Return (carton loads in order, total unused capacity
    counting oversized cartons as zero unused).
23. `rate_signature` pools V by stock and buys bundles of 32 impressions per
    stock. Return (total bundles needed, unused impressions per stock ordered
    1 to 5 including zeros).
24. `rate_peak` finds the longest contiguous stretch of jobs with ink at
    least 2. Return (start index, length, sum B in stretch).
25. `rate_commission` charges 7 percent of B rounded to nearest integer with
    halves up on each job. Return (sum of charges, charge computed once on
    combined B by same rule, signed difference of first minus second).
26. `rate_pairing` pairs successive occurrences of each stock, first with second,
    third with fourth and so on. Save the smaller B in each pair. Return
    (total savings, sorted unpaired indices).
27. `rate_capacity` runs jobs sequentially, each taking ceil(V/6) minutes.
    Return (total minutes, index of first job finishing strictly after minute
    30, minutes beyond 30 floored at zero).
28. `rate_balance` divides jobs at a cut between jobs into two nonempty groups
    preserving order. Minimize absolute difference in combined B. Return (earliest
    right group start index achieving minimum, minimum difference). Return (-1, 0)
    if no cut exists.
29. `rate_reserve` allocates 60 impressions of stock per stock number. Deduct
    V in input order only when fully covered. Return (rejected indices in order,
    total impressions accepted, remaining reserve summed over all five stocks).
30. `rate_threshold` for each observed ink level finds the first job where
    cumulative B for that ink reaches 100. Return (crossing indices sorted
    ascending, sum of final B totals for levels that never reach 100).

## Printing press type trays

Implement these functions in `services.py`. Each takes one positional argument, a rectangular list of strings. Each character is a decimal digit from 0 to 5 indicating stack height. Zero means vacant. A tray is either `[]` or has 1 to 8 rows and 1 to 8 columns. Treat `[]` as 0 by 0. Use zero-based `(row, column)` coordinates from the upper left. Rows go down and columns go right. Neighbors share a side. The rim consists of cells on any outer edge. Components use neighbor steps.

Return the listed fields in order in a tuple. All sequences including coordinates are tuples. List cells in row-major order and row or column results in index order unless specified. For extrema with no candidates return zero and use `()` for missing coordinates or records. Break ties for a single choice by earliest coordinate or lexicographically smallest record unless specified. Every operation starts with the original tray.

1. `grid_margins` returns each row's count of leading zeros, each row's count of trailing zeros, and the sum of inclusive widths from first through last occupied cell in each nonempty row. An all-zero row counts fully at both ends.
2. `grid_seams` considers cuts between consecutive columns across the full tray. Score each cut by summing absolute height differences across it. Return all scores from left to right, the minimum, and every column index immediately left of a minimizing cut.
3. `grid_islands` returns the sizes of occupied components in descending order, the number touching the rim, and the total height in components that miss the rim.
4. `grid_pockets` finds vacant components disjoint from the rim. Return their count, their combined area in cells, and their individual perimeters in ascending order, counting sides against occupied cells.
5. `grid_plateau` considers occupied components connected only through equal heights. Return the largest size, the number of components of this size, and the first cell among all such components.
6. `grid_exposure` counts exposed vertical unit faces, treating outside heights as zero. Return the total, the subtotal along the outside boundary, and the cells exposing at least one face on each of their four sides.
7. `grid_proof` rotates the tray 180 degrees. Return the resulting rows as strings, the count of positions whose heights changed, and the sum of absolute height changes at all positions.
8. `grid_roller` visits rows top to bottom, alternating left to right then right to left. Skip zeros and join the remaining digits without separators. Return this string, the number of changes between consecutive digits, and the longest constant run length in it.
9. `grid_center` considers every occupied cell as a pickup point. Its cost is the sum of Manhattan distances to all cells weighted by each destination height. Return the minimum cost, a chosen pickup coordinate, and the number of optimal points.
10. `grid_compact` slides occupied stacks straight down within their columns preserving vertical order. Return the new rows as strings, the number of stacks that moved, and the total distance moved counting each stack once.
11. `grid_lift` starts at all height-5 cells and spreads through occupied cells at one neighbor step per tick. Return counts newly reached at each tick starting at zero and ending at last arrival, and total height of unreachable occupied cells. Without sources the counts are empty.
12. `grid_rise` considers paths of occupied cells with strictly increasing heights along neighbor steps. Return maximum path length in cells, number of distinct maximum paths, and all possible starting cells of maximum paths. Singletons count.
13. `grid_window` considers every axis-aligned 2 by 3 window of two rows. Return maximum total height, all maximizing top-left coordinates, and the count of windows with exactly one vacancy.
14. `grid_chase` considers all nonempty axis-aligned rectangles of entirely occupied cells. Return maximum area, number attaining it, and a chosen maximizing record `(top, left, bottom, right)` with inclusive bounds.
15. `grid_diagonal` groups cells by row minus column. Return sums of heights in increasing order of that difference, the count of groups containing no zeros, and the largest within-group height range.
16. `grid_balance` considers every row as a fulcrum. Sum height times vertical distance above and below it separately. Return all signed differences (above minus below), minimum absolute difference, and every row index attaining this minimum.
17. `grid_spacing` considers unordered occupied cell pairs sharing the same height. Return pair count, minimum Manhattan distance, and the number of pairs at that distance.
18. `grid_sorter` stably sorts each row by decreasing height, zeros included. Return sorted row strings, total minimum adjacent swaps within rows, and row indices that need no swaps.
19. `grid_silhouette` looks down each column from above the first row. A stack is visible when strictly taller than every earlier stack in that column. Return all visible occupied cells, visible counts by column, and total height hidden.
20. `grid_trim` removes all completely vacant rows and columns, including interior ones. Return remaining row strings and the original indices of removed rows and removed columns as separate fields.
21. `grid_print` treats cells of odd height as ink. Return the number of horizontal ink runs (maximal consecutive ink cells within rows), number of vertical runs, and coordinates belonging to runs of length at least two in both directions.
22. `grid_stamp` applies one simultaneous pass. Each cell receives the lower median of its own and its in-bounds neighbors' heights, including zeros. Return new row strings and counts of cells increasing and decreasing separately.
23. `grid_route` considers all paths from upper left to lower right using only right and down steps, including vacancies. Return minimum path height sum including endpoints, number of minimizing paths, and lexicographically first minimizing move string using D and R. For an empty tray use an empty string.
24. `grid_overflow` repeatedly removes one layer from every positive stack, simultaneously, until empty. Return the occupied counts before each pass, the number of passes removing an odd number of units, and coordinates emptied in the final pass.
25. `grid_cracks` finds maximal horizontal vacant runs bounded immediately on both sides by occupied cells of equal height. Return the records `(row, start_column, length)` in reading order and total units needed to fill each gap to its bounding height, summed across gaps.
26. `grid_pins` finds occupied cells whose removal alone increases the number of occupied components. Return their coordinates and the largest increase caused by one removal.
27. `grid_quads` splits at every crossing of internal row and column boundaries into four nonempty rectangles. Score by largest minus smallest of the four height sums. Return minimum score, number of minimizing crossings, and chosen coordinate of the top-left cell in the lower-right rectangle.
28. `grid_complements` considers neighboring pairs whose heights sum to five, including vacancies. Return number of unordered matching pairs, coordinates involved in at least two matches, and total height of cells involved in none.
29. `grid_spiral` reads all digits clockwise around the perimeter starting at top left moving right, then repeats on inner layers. Visit each cell once. Return the joined string and layer height sums from outside in.
30. `grid_drain` sends each occupied cell to its lowest strictly lower neighbor, breaking ties by coordinate, repeating until no lower neighbor exists. Include vacant destinations. Return distinct final coordinates in reading order, counts of occupied origins ending at each in the same order, and maximum steps taken.

## Press controls

Each named function in services.py takes a list of (event, n) tuples in
arrival order. Event is the string A or B, n is an integer 1..9. Start
at X=Y=0. Each event performs one transition below. Return (final X,
final Y, number of events on which X changed). No other changes apply.

* clamp means set X to min(X, n), adding any removed amount to Y.
* batch means add n to X, then move as many full groups of 5 as possible from X to Y, incrementing Y once per group.
* queue means increase X by n if X+n is at most 10, otherwise add n to Y instead.
* drain means remove up to n from X, adding any unsatisfied demand to Y.
* flip means replace X by Y and Y by the previous X plus n.
* peak means add n to X then set Y to the larger of Y and X.
* rework means add n to Y then replace X with the absolute difference between X and the new Y.
* token means if Y is positive decrease it by one and add n to X, otherwise set Y to n.
* mark means set X to n when n is even, otherwise move all X into Y and set X to zero.
* fold means add X modulo n to Y, then set X to X divided by n rounded down.

* press_clamp_batch uses clamp for A and batch for B.
* press_clamp_queue uses clamp for A and queue for B.
* press_clamp_drain uses clamp for A and drain for B.
* press_clamp_flip uses clamp for A and flip for B.
* press_clamp_peak uses clamp for A and peak for B.
* press_clamp_rework uses clamp for A and rework for B.
* press_batch_queue uses batch for A and queue for B.
* press_batch_drain uses batch for A and drain for B.
* press_batch_flip uses batch for A and flip for B.
* press_batch_peak uses batch for A and peak for B.
* press_batch_rework uses batch for A and rework for B.
* press_batch_token uses batch for A and token for B.
* press_queue_drain uses queue for A and drain for B.
* press_queue_flip uses queue for A and flip for B.
* press_queue_peak uses queue for A and peak for B.
* press_queue_rework uses queue for A and rework for B.
* press_queue_token uses queue for A and token for B.
* press_queue_mark uses queue for A and mark for B.
* press_drain_flip uses drain for A and flip for B.
* press_drain_peak uses drain for A and peak for B.
* press_drain_rework uses drain for A and rework for B.
* press_drain_token uses drain for A and token for B.
* press_drain_mark uses drain for A and mark for B.
* press_drain_fold uses drain for A and fold for B.
* press_flip_peak uses flip for A and peak for B.
* press_flip_rework uses flip for A and rework for B.
* press_flip_token uses flip for A and token for B.
* press_flip_mark uses flip for A and mark for B.
* press_flip_fold uses flip for A and fold for B.
* press_flip_clamp uses flip for A and clamp for B.
* press_peak_rework uses peak for A and rework for B.
* press_peak_token uses peak for A and token for B.
* press_peak_mark uses peak for A and mark for B.
* press_peak_fold uses peak for A and fold for B.
* press_peak_clamp uses peak for A and clamp for B.
* press_peak_batch uses peak for A and batch for B.
* press_rework_token uses rework for A and token for B.
* press_rework_mark uses rework for A and mark for B.
* press_rework_fold uses rework for A and fold for B.
* press_rework_clamp uses rework for A and clamp for B.
* press_rework_batch uses rework for A and batch for B.
* press_rework_queue uses rework for A and queue for B.
* press_token_mark uses token for A and mark for B.
* press_token_fold uses token for A and fold for B.
* press_token_clamp uses token for A and clamp for B.
* press_token_batch uses token for A and batch for B.
* press_token_queue uses token for A and queue for B.
* press_token_drain uses token for A and drain for B.
* press_mark_fold uses mark for A and fold for B.
* press_mark_clamp uses mark for A and clamp for B.
* press_mark_batch uses mark for A and batch for B.
* press_mark_queue uses mark for A and queue for B.
* press_mark_drain uses mark for A and drain for B.
* press_mark_flip uses mark for A and flip for B.
* press_fold_clamp uses fold for A and clamp for B.
* press_fold_batch uses fold for A and batch for B.
* press_fold_queue uses fold for A and queue for B.
* press_fold_drain uses fold for A and drain for B.
* press_fold_flip uses fold for A and flip for B.
* press_fold_peak uses fold for A and peak for B.
