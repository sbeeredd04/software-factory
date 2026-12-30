# Museum lighting desk

Edit lamp.py only. Keep the existing API and tests working. Complete the priority change first, then as many independent queries as possible. Use pure functions, Python 3.11 standard library, and leave inputs unchanged. No CLI needed. Run python3 -m unittest.

All times and measurements are nonnegative integers. A span [start, end] covers minutes start through end - 1. A log row [room, start, end, lux] describes one lamp. Spans have positive duration and can overlap. Inputs may be empty, unsorted or repeated. Room and lamp names are strings. Break name ties in ascending alphabetical order.

1. priority(lux, limit, occupied) now returns "urgent" at or above twice the positive limit, even when empty. Above the limit but below twice, return "check" if occupied or "dim" otherwise. Return "normal" in all other cases.
2. merge(spans) returns sorted disjoint spans combining overlaps and touching endpoints.
3. gaps(spans, start, end) returns sorted maximal uncovered spans within this positive window, clipping to the window.
4. peak(log) returns [minute, lux] for the earliest highest sum across active lamps in all rooms. Return [] if no positive light.
5. totals(log, start, end) returns a dict of lux-minutes per room within the window. Include all rooms in the log even if their total is zero. Overlaps add.
6. bright(log, limit) returns a dict of minutes per room when combined lux was strictly above limit. Include zero counts.
7. leaders(log, k) returns up to k room names ranked by descending total lux-minutes over the whole log. Include zero totals.
8. streak(samples, limit) takes chronological lux readings one per minute and returns [start_index, length] for the longest contiguous run strictly above limit. Prefer earliest. Return [] if none.
9. smooth(samples, width) returns the integer median of each consecutive full window in order. For even widths use the floor of the mean of the middle pair. Width is positive.
10. alerts(samples, rise) returns indices where the reading rose by at least rise from the previous reading. Suppress further alerts for the next two indices after each emitted alert. Rise is positive.
11. schedule(jobs) takes [lamp, start, end] rows for one technician and returns lamp names in service order. Repeatedly choose the compatible job finishing earliest, then earliest start, then name. Touching jobs are compatible.
12. groups(rooms, links) returns connected components of the lighting network. Links are undirected pairs of names drawn from rooms. Include isolated rooms. Sort each component and sort the result lexicographically. Return lists throughout.
