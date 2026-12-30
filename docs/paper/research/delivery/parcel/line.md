## Parcel sorting stations

Implement each independent report in `services.py`. Its single positional
argument is a list of event tuples `(station, action, n)`. Stations in order
are integers 1, 2, 3, 4. Actions R, S and T are uppercase one-character strings.
Each n is an integer from 1 through 9. Use input order, zero-based indices and
only the fields relevant to the report. Begin with empty collections and zero
counts unless specified. Return tuples for the result and all nested sequences,
including empty ones. Preserve duplicates unless a rule removes them.

1. `line_manifest` R registers parcel number n at this station if absent everywhere. S forwards n here from any other station if registered. T removes n only if currently here. Return (successful forward count, successful removal count, remaining (number, station) pairs sorted by number).

2. `line_belts` Each station has a belt. R inserts n at the front, S inserts n at the back. T takes one from the end with the smaller value, front on ties, skipping empty belts. Return (removed values in order, final belts front first in station order).

3. `line_dispatch` R submits a job with priority n, higher numbers first. S raises every waiting job from this station by n. T dispatches the highest priority job across all stations, oldest on ties, if any. Return (submission indices in dispatch order, waiting indices in current priority order using the same tie rule).

4. `line_turnstile` R sets a station's skip counter to n. Each S there with positive counter decrements it and diverts n items. Otherwise S admits n. T cancels that station's remaining skips. Return (diverted items, admitted items, remaining counters in station order).

5. `line_carousel` One shared circular line starts empty. R appends n to the back. S moves the front to the back n times if nonempty. T removes the first occurrence of n, if present. Return (final line from front, event indices of successful T actions in order, failed removal count).

6. `line_route` Each station initially routes to itself. R sets its destination to station number 1+((n-1) mod 4). S restores self-routing there. T sends one parcel from that station along exactly n successive routing steps following the current destinations. Return (final stations reached by T parcels in event order, final destinations in station order).

7. `line_scales` Each station has a zero offset. R sets the offset to n. S subtracts n from the offset, allowing negatives. T measures max(0,n minus offset). Return (T measurements in order, stations reporting zero at least once sorted uniquely, sum of measurements).

8. `line_dock` R requests n ticks of exclusive access to a shared dock starting at event index i, ending just before i+n. Reject requests while occupied. S by the occupant releases early. T by the occupant extends the current end by n ticks. Return (accepted R indices in order, rejected count, station occupying at tick len(events) or zero).

9. `line_rejects` R adds parcel number n to a shared rejection list, including duplicates. S clears every copy of n. T retries the oldest copy of each distinct number, in order of those copies' arrivals, removing them. Return (retried numbers in order, remaining numbers oldest first).

10. `line_weight` Each station starts at capacity five and load zero. R offers weight n, rejected whole if it would exceed capacity. S sets capacity to n and unloads any excess. T unloads everything there. Return (rejected weight, weight unloaded by S, final loads in station order).

11. `line_tags` R toggles tag n at this station. S copies this station's entire tag set to its cyclic successor in station order, replacing the successor's tags. T clears tag n everywhere. Return (sorted tags per station in station order, sorted tags present at two or more stations).

12. `line_buffer` All stations share a buffer of length three. R appends n, ejecting the oldest if full. S appends n only if space remains. T removes up to n newest entries. Return (ejected values in order from R only, skipped S count, buffer oldest first).

13. `line_override` R saves this station's current cost rate on its own stack and sets the rate to n. Initial rates are one. S restores and pops one saved rate if possible. T incurs n times the current rate there. Return (total cost, final rates in station order, total saved rates still stacked counted by entries).

14. `line_repeat` R records scan n at the station, ignoring it if the same station accepted n within the previous three event indices. S forgets that number there. T forgets all numbers there. Return (ignored R indices in order, count of accepted scans, number of distinct accepted numbers across all time).

15. `line_tickets` R issues n tickets numbered consecutively from one globally, each assigned to this station. S voids up to n of its oldest unserved tickets. T calls up to n oldest unserved tickets globally. Return (called numbers in order, voided count, remaining ticket numbers ascending).

16. `line_target` Find contiguous blocks with sum of n exactly 12. Return (all (start, exclusive end) pairs sorted by start, number of distinct event indices covered by these blocks).

17. `line_weave` Find a longest nonempty contiguous block where successive differences of n are nonzero and alternate in sign. Singletons qualify. Return (length, all starting indices at that length ascending), or (0,()) on empty input.

18. `line_heavier` For each event find the first later event with strictly larger n. Return (forward index distances in event order using zero when absent, number of events without such a later event).

19. `line_reserve` Choose event indices with no two consecutive, maximizing the sum of their n values. Break ties by fewer indices then lexicographically smallest increasing tuple. Return (sum, chosen indices), allowing the empty selection.

20. `line_disorder` Count pairs i before j on different stations with n at i strictly greater than n at j. Return (pair count, sum of index distances, counts by station of the earlier event in station order).

21. `line_lanes` At tick i event i adds a job of duration n to the lane offering the earliest possible start, choosing lane one on ties. Two lanes start free and process jobs in order assigned without preemption or avoidable delay. Return (lane numbers in event order, sum of waiting times before start, last finish ticks of lanes one and two using zero for unused lanes).

22. `line_flood` Treat n values as adjacent columns. Each column can hold spare items up to the smaller of the maximum heights to its left and right, with the column itself included in both maxima. Return (total spare capacity above current heights, indices with positive spare capacity ascending).

23. `line_pallet` Choose a contiguous block maximizing its length times its minimum n. Break ties by earliest start then shortest length. Return (product, start, length, minimum), or (0,-1,0,0) if empty.

24. `line_zones` Each event covers integer addresses from n through n plus the station number minus one. Merge overlapping or adjacent coverage into maximal consecutive intervals. Return (inclusive endpoint pairs sorted by start, total distinct addresses, uncovered address count between first and last covered). Empty counts are zero.

25. `line_components` Connect two stations if they ever recorded the same n, irrespective of action. Include all four stations. Return (connected components as ascending station tuples sorted by smallest member, number of distinct direct undirected connections excluding self-links).

26. `line_circle` Take all cyclic left rotations of the n sequence. Return (lexicographically smallest rotated tuple, all shift counts producing it from zero through length minus one ascending), or ((),()) on empty input.

27. `line_record` After each event, give the lead to the station with the largest cumulative sum of n, ties to the lower station number. Return (lead history with consecutive repeats collapsed, ticks spent leading per station in station order). Each event counts as one tick.

28. `line_jump` From event i jump forward one through n indices using that event's n. Start at index zero and reach the last event in the fewest jumps. Prefer the lexicographically smallest index path. Return (jump count, path including endpoints), or (0,()) on empty input.

29. `line_reorder` Sort events by station ascending and within each station by n descending, preserving ties in input order. Return (original indices in that order, minimum adjacent swaps needed to realize this order, count of events retaining their original position).

30. `line_balance` Find all indices where removing that event would make the sums of n at even and odd indices equal after renumbering. Return (qualifying indices ascending, sum of removed values across these independent choices).
