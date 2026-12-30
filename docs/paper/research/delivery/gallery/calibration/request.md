# Canal operations reports

Implement as many of these 72 independent reports as the deadline allows. Each is worth the same.
Put every named function you deliver in reports.py and add unittest coverage. Preserve the existing
channel.free behavior and leave channel.py and test_original.py untouched. Use Python 3.11 and
the standard library only.

Each function takes one positional argument, a list of the tuples specified for its group.
Use pure functions. Never mutate input or retain state across calls. All names and identifiers
are nonempty strings. Times are nonnegative integer minutes. Counts and measurements are integers.
Inputs are valid and can be unsorted. Use ordinary Python types, including tuples where shown.
Sort output lists in ascending Python order unless specified. Break any remaining ties by
ascending tuple order. Empty lists give [] for list results, 0 for numeric results and None for
single selections. Apply the same rules if no candidate qualifies. Include zero counts in
per-key reports for every observed key unless a filter is specified.

## Lock queues

Rows are (time, lock, boat, action). Process each lock separately by time, preserving input order
at equal times. Start with an empty FIFO queue. A 'join' appends an absent boat. A 'leave'
removes any queued boat. A 'pass' removes only the front boat and completes a passage.
Any action that cannot apply is rejected and changes nothing. Rejoining starts a new wait.
Wait runs from accepted join to removal. For boats still waiting use the last event time
across all locks, including rejections, as the horizon.

- `lock_lines` returns (lock, list of boats in final queue order) per lock.
- `lock_peaks` returns (lock, maximum queue size, earliest time at that size) per lock, using 0 for time if always empty.
- `lock_rejects` returns (lock, rejected joins, rejected leaves, rejected passes) per lock.
- `lock_faults` returns (lock, boat, rejection count) for pairs with rejections.
- `lock_service` returns (lock, passages, accepted leaves, boats still queued) per lock.
- `lock_passages` returns (time, lock, boat, wait) for every passage.
- `lock_abandoned` returns (lock, boat, sum of waits ending in accepted leave) for pairs with such leaves.
- `lock_pending` returns (lock, boat, wait) per still queued boat.
- `lock_oldest` selects (lock, boat, wait) with greatest pending wait.
- `lock_slowest` selects (lock, boat, wait) with greatest passage wait.
- `lock_repeat` returns (boat, passage count) for boats with at least two passages across all locks combined.
- `lock_routes` returns (boat, sorted list of distinct locks passed) for boats passing at least two distinct locks.
- `lock_exposure` returns (lock, total wait including leaves and pending) per lock.
- `lock_load` returns total minutes summed across locks with at least two boats queued at that lock.
- `lock_active` returns (lock, minutes with nonempty queue) per lock.
- `lock_front` returns (lock, boat, minutes spent at front) for pairs with positive front time.
- `lock_resets` returns (lock, time) each time a removal empties its queue, including duplicates.
- `lock_retries` returns (lock, boat, accepted joins) for pairs with at least two accepted joins.
- `lock_medians` returns (lock, lower median passage wait) for locks with passages.
- `lock_spread` returns (lock, largest minus smallest passage wait) for locks with passages.
- `lock_streaks` returns (lock, longest run of consecutive accepted events of any kind) per lock. Rejections break runs.
- `lock_skips` returns (lock, total boats ahead of accepted leavers just before removal, summed over leaves) per lock.
- `lock_pressure` returns (lock, boat, count) for pairs whose join was rejected while already at front, counting only those rejections.
- `lock_busiest` selects (lock, passages) with most passages among locks with at least one.

## Depth readings

Rows are (time, station, depth) with signed integer depth. At each station keep only the last
input reading at each time, then process by increasing time. A reading holds until the next
reading at that station or the global last time. The final instant counts as a reading even
if its duration is zero. Shallow means depth below 5. A run is a maximal consecutive sequence
of readings at one station with the specified property. A step connects adjacent readings
at one station. Its change is later depth minus earlier depth.

- `depth_latest` returns (station, last time, last depth) per station.
- `depth_edits` returns (station, number of discarded rows) per station.
- `depth_range` returns (station, minimum depth, maximum depth, earliest time of minimum) per station.
- `depth_net` returns (station, final depth minus initial depth) per station.
- `depth_median` returns (station, lower median depth across retained readings) per station.
- `depth_mode` returns (station, most frequent retained depth, frequency) per station, choosing smaller depth on ties.
- `depth_exposure` returns (station, shallow minutes) per station.
- `depth_deficit` returns total over shallow readings of (5 minus depth) times duration.
- `depth_integral` returns (station, sum of depth times duration) per station.
- `depth_entries` returns (station, start time) per shallow run including initial shallow readings.
- `depth_escapes` returns (station, time, depth) for each first nonshallow reading immediately following a shallow one.
- `depth_spells` returns (station, start time, duration) per shallow run including zero durations.
- `depth_worst` selects (station, start time, duration) for the longest shallow run in minutes.
- `depth_flat` returns (station, maximum number of consecutive identical depths) per station.
- `depth_rising` returns (station, most consecutive strictly positive steps) per station.
- `depth_turns` returns (station, time, depth) for strict local maxima and minima with two immediate neighbors.
- `depth_variation` returns (station, sum of absolute step changes) per station.
- `depth_drop` selects (station, later time, positive drop magnitude) for the largest strictly downward step.
- `depth_jumps` returns (station, later time, signed change) per step of absolute change at least 4.
- `depth_gaps` returns (station, earlier time, step length in minutes) per step longer than 6 minutes.
- `depth_sparse` selects (station, earlier time, step length in minutes) for the longest step.
- `depth_records` returns (station, time, depth) for readings strictly below all preceding depths, excluding the first.
- `depth_rebound` returns (station, greatest later minus earlier depth over any pair, floored at zero) per station, using zero for singletons.
- `depth_sync` returns (time, number of stations with a shallow retained reading at exactly that time) for counts of at least two.

## Maintenance closures

Rows are (reach, crew, start, end). Intervals contain integer minutes from start inclusive to
end exclusive, with start < end <= 240. Keep duplicate jobs. A block is a maximal stretch of
consecutive covered minutes, merging touching jobs. A gap is an internal uncovered stretch
between consecutive blocks. Work per reach unless stated otherwise. Concurrent jobs count
duplicates. Concurrent crews count distinct crews.

- `work_blocks` returns (reach, start, exclusive end) per block.
- `work_gaps` returns (reach, start, duration) per gap.
- `work_longest` selects (reach, start, duration) for the longest block.
- `work_pause` selects (reach, start, duration) for the longest gap.
- `work_union` returns (reach, covered minutes) per reach.
- `work_waste` returns (reach, sum of job lengths minus covered minutes) per reach.
- `work_peak` returns (reach, maximum concurrent jobs, earliest minute at maximum) per reach.
- `work_staff` returns (reach, maximum concurrent crews, earliest minute at maximum) per reach.
- `work_solo` returns (reach, minutes with exactly one job) per reach.
- `work_shared` returns (reach, minutes with at least two concurrent crews) per reach.
- `work_self` returns (crew, minutes with at least two concurrent jobs across all reaches combined) per crew.
- `work_split` returns (crew, minutes working on at least two distinct reaches simultaneously) per crew.
- `work_pairs` returns (reach, smaller crew, larger crew, shared minutes) per distinct crew pair with positive simultaneous time there.
- `work_crew` returns (crew, covered minutes across all reaches combined, counting each minute once) per crew.
- `work_routes` returns (crew, sorted list of distinct reaches worked) per crew.
- `work_exclusive` returns (reach, crew, minutes as sole active crew there) per observed reach and crew pair.
- `work_first` returns (reach, earliest start, sorted list of distinct crews starting then) per reach.
- `work_last` returns (reach, latest end, sorted list of distinct crews ending then) per reach.
- `work_double` returns (reach, start, duration) per maximal consecutive stretch with at least two concurrent jobs.
- `work_dense` selects (reach, start, duration) for the longest consecutive stretch with at least two concurrent crews.
- `work_repeat` returns (reach, crew, start, end, multiplicity) per exact job repeated at least twice.
- `work_cross` returns (reach, number of unordered overlapping job pairs from different crews) per reach. Touching alone does not overlap.
- `work_system` returns minutes when every observed reach is covered simultaneously.
- `work_windows` returns (start, duration) per gap in the combined coverage of all reaches.
