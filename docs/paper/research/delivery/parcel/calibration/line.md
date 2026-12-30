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
