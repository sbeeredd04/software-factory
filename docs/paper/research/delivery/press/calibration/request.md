# Fabric mill reports

You have 240 seconds. Implement as many reports as possible by the deadline.
All 72 reports have equal value. Add and run unittest tests. Preserve channel.free
and leave channel.py and test_original.py unchanged. Use only the Python standard
library.

In reports.py define each named function with one argument, a list of events.
Each event is a list in the format for its section. Replay in input order from
fresh state. Return plain Python values without changing the input or doing I/O.
IDs are nonempty strings. All numbers are integers. Inputs follow the stated
formats. Event indices start at zero and count every event in the input.

Maps are dicts over all IDs seen in the section's input, even if an operation
fails. Include zeros and empty lists. Rows and sequences are lists. Sort rows by
ID then position unless another order is given. Choose the lexicographically
smallest ID on ties. Return None for a missing single winner, index or time,
0 for an empty count, sum, peak or length, and empty collections where applicable.

## Yarn stock

Each [operation, shade, units] has positive units. Each "put" adds a distinct
lot identified by event index. Within each shade, "take" draws oldest first
and "spoil" draws newest first. Fulfill as much as possible. Discard excess
demand. A draw touching several lots records one movement per lot in draw order.

- `yarn_stock` maps shades to remaining units.
- `yarn_used` maps shades to units actually taken.
- `yarn_waste` maps shades to units actually spoiled.
- `yarn_short` maps shades to unfilled take units.
- `yarn_excess` sums unfilled spoil units.
- `yarn_lots` lists surviving [shade, lot, units] rows.
- `yarn_moves` lists [draw index, lot, units] movements chronologically.
- `yarn_empty` lists depleted lot indices in depletion order.
- `yarn_misses` lists event indices of partially or wholly unfilled draws, in order.
- `yarn_split` counts draws touching at least two lots.
- `yarn_peak` maps shades to peak units on hand.
- `yarn_high` gives peak total units on hand across shades at one time.
- `yarn_trace` lists total units on hand after each event.
- `yarn_oldest` gives the oldest surviving lot index.
- `yarn_dry` maps shades to counts of transitions from positive stock to zero.
- `yarn_partial` lists indices of surviving lots below initial size in ascending order.
- `yarn_leader` gives the shade with most units taken, requiring positive use.
- `yarn_age` sums units times (draw index minus lot index) for take movements only.

## Loom shifts

Events [time, loom, command] have nondecreasing nonnegative times. Each loom is
idle at time 0. Commands "start", "jam" and "fix" respectively change idle to
running, running to blocked and blocked to running. The "stop" command changes
running or blocked to idle.
Reject all other transitions. Intervals are half open. Close open intervals at
the last input time for duration calculations only. Count even zero-time
transitions. For concurrency measure only positive-duration spans.

- `loom_state` maps looms to final strings idle, running or blocked.
- `loom_work` maps looms to running time.
- `loom_loss` maps looms to blocked time.
- `loom_rest` maps looms to idle time.
- `loom_starts` maps looms to accepted start counts.
- `loom_jams` maps looms to accepted jam counts.
- `loom_resumes` counts accepted fixes across looms.
- `loom_rejects` lists rejected event indices in order.
- `loom_runs` lists [loom, begin, end] for every entry into running, including zero lengths.
- `loom_longest` maps looms to longest single running interval lengths.
- `loom_first` maps looms to first accepted start times.
- `loom_open` lists nonidle loom IDs in sorted order.
- `loom_abort` lists indices of stops from blocked in order.
- `loom_peak` gives the most simultaneously running looms.
- `loom_busy` gives time with at least one loom running.
- `loom_parallel` gives time with at least two looms running.
- `loom_best` gives the loom with most running time, requiring positive time.
- `loom_trace` lists the running loom count immediately after each event, even at ties.

## Roll inspection

Each [roll, begin, end, grade] overwrites the grade of every metre in [begin, end)
with 0 (clear), 1 (minor) or 2 (major). Bounds satisfy 0 <= begin < end <= 500.
Each roll spans zero to its largest end, initially clear. A band is a maximal
half-open interval of equal final grade. A fault joins adjacent nonclear metres
even across grade changes. Scores sum grades. Historical changes compare each
metre immediately before and after each write.

- `roll_length` maps rolls to lengths.
- `roll_clear` maps rolls to final clear lengths.
- `roll_minor` maps rolls to final minor lengths.
- `roll_major` maps rolls to final major lengths.
- `roll_score` maps rolls to final scores.
- `roll_bands` lists [roll, begin, end, grade] for every band.
- `roll_faults` lists [roll, begin, end] for every fault.
- `roll_count` maps rolls to fault counts.
- `roll_cleanest` maps rolls to longest clear band lengths.
- `roll_widest` gives the longest fault length across rolls.
- `roll_first` maps rolls to first faulty positions or None.
- `roll_good` lists entirely clear roll IDs in sorted order.
- `roll_worst` gives the roll with highest final score, requiring positive score.
- `roll_fixed` maps rolls to counts of metre changes from nonclear to clear.
- `roll_raised` maps rolls to counts of metre changes to higher grades.
- `roll_repeat` lists indices of writes changing no grades in order, ignoring length growth.
- `roll_trace` lists the combined score across rolls after each event.
- `roll_peak` maps rolls to highest scores reached during replay.

## Dye kettle

Each [operation, job, n] has positive n. book creates a job needing n ticks
at priority zero. Reject repeat bookings forever. boost adds n to a pending
job's priority and cancel discards its remaining work (ignore n). Reject boosts
and cancellations of nonpending jobs. Only [run, "", n] advances the clock,
initially zero. The empty string is never a job. Each tick runs the pending
job of highest priority, breaking ties by earliest booking, or idles if none.
A job finishes at the end of its last tick. Each run lasts at most 500 ticks.

- `dye_clock` gives final time.
- `dye_left` maps jobs to remaining work, zero after cancellation.
- `dye_work` maps jobs to ticks actually served, including before cancellation.
- `dye_lost` maps jobs to ticks discarded by cancellation.
- `dye_rank` maps jobs to last priority, retained after departure, zero if never booked.
- `dye_queue` lists pending IDs in next-service order.
- `dye_first` maps jobs to start times of first service.
- `dye_end` maps jobs to completion times, None unless finished.
- `dye_done` lists completed IDs in completion order.
- `dye_void` lists cancelled IDs in cancellation order.
- `dye_rejects` lists rejected event indices in order.
- `dye_idle` counts idle ticks.
- `dye_trace` lists total remaining work after each event.
- `dye_peak` gives peak number of pending jobs.
- `dye_spans` lists chronological [job, start, end] maximal uninterrupted service intervals across events, excluding idle ticks.
- `dye_switches` counts adjacent ticks serving different jobs, excluding pairs containing idle time.
- `dye_wait` maps jobs to pending ticks without service through completion, cancellation or final time.
- `dye_slowest` gives the completed job with longest time from booking to completion.
