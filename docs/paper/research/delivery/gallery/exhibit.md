## Frame restoration

Implement each function below in `reports.py`. Each takes one list of tuples and leaves it unchanged. In all three sections, indices start at zero in the original input. Strings are nonempty. Numbers are nonnegative integers. Sort lists in ascending Python order unless directed otherwise. Return an empty list for no rows, zero for empty scalar totals and `()` for missing single rows. Break any remaining ties by smallest output tuple.

Replay `(day, frame, bench, action, units)` by day then index. Each frame starts inactive. An inactive frame accepts only `open`, starting a cycle at that bench with units outstanding. Identify the cycle by its opening index. An active frame rejects `open`. It accepts `move` only to a different bench, which becomes current. All other actions need the current bench. `find` adds units. `fix` removes up to units, accepting even a zero repair. `pass` ends the cycle only at zero outstanding. `scrap` ends it at any balance. Only open, find and fix use units. Rejected events have no effect. Include unfinished cycles unless specified. Bench totals use the bench at the event.

- `frame_rejected` lists rejected indices in replay order.
- `frame_trace` lists accepted (index, cycle, outstanding after event) in replay order, retaining the balance at closure.
- `frame_waiting` lists active (frame, bench, balance, cycle) at end by decreasing balance then opening replay order.
- `frame_ready` lists active zero-balance (bench, frame) at end.
- `frame_passes` lists (cycle, pass day minus opening day) in pass order.
- `frame_scrapped` totals outstanding units at scrap events.
- `frame_waste` lists (fix index, unused units) for accepted fixes with unused units.
- `frame_output` lists (bench, units actually repaired) for positive totals by decreasing total then bench.
- `frame_defects` lists (frame, total units from opens and finds) for frames ever opened.
- `frame_moves` lists (source, destination, move count) for each accepted route.
- `frame_paths` lists (cycle, tuple of benches visited) including opening and every accepted move in order.
- `frame_returns` lists move indices revisiting a bench within that cycle in replay order.
- `frame_repeat` lists (frame, cycle count) for frames opened more than once.
- `frame_resets` lists (previous cycle, next cycle, days between closure and reopening) for consecutive cycles of each frame.
- `frame_peak` gives (index, total active balance) at the earliest replay maximum after any accepted event.
- `frame_staffing` lists (bench, maximum simultaneous active frames) for each bench ever occupied, measured after each event.
- `frame_redo` lists accepted find indices that raise a zero balance above zero.
- `frame_first_clear` lists (cycle, index) at the first accepted zero balance in each cycle that reaches zero, opening included.
- `frame_slowest` gives (cycle, elapsed days) for the longest closed cycle, ties by smaller cycle.
- `frame_busy` lists (day, distinct frames with accepted events) for days with accepted events.
- `frame_stranded` lists active frame names with no positive repair in their current cycle.
- `frame_specialists` lists (frame, tuple of sorted distinct benches making positive repairs) for frames repaired at multiple benches across all cycles.
- `frame_closures` lists (bench, pass count, scrap count) for each closing bench.
- `frame_transit` totals balances carried across accepted moves, counting each move.
- `frame_backlog` lists (day, active count, total active balance) after each input day, even days with only rejections.
- `frame_rescues` lists frames with a passed cycle following any earlier scrapped cycle, once each.

## Lighting sensors

Read `(sensor, minute, lux)`. Keep only the last input row per sensor and minute. In time order per sensor each retained reading covers that minute and the next four, cut short just before the next reading. Other minutes are missing. A run is a maximal sequence of consecutive covered minutes satisfying the stated condition for one sensor. Use half-open intervals throughout. Bright means above 100 lux, dim means below 20 and normal means 20 through 100. Exposure sums lux over covered minutes. Include every observed sensor in per-sensor lists unless filtered.

- `light_corrections` lists discarded indices.
- `light_coverage` lists (sensor, covered minute count).
- `light_exposure` lists (sensor, exposure) by decreasing exposure then sensor.
- `light_excess` totals lux above 100, counting only the excess per bright minute across sensors.
- `light_bands` lists (sensor, dim minutes, normal minutes, bright minutes).
- `light_gaps` lists (sensor, start, end) for internal missing intervals between covered runs.
- `light_alerts` lists (sensor, start, end) for bright runs lasting at least three minutes.
- `light_longest` gives (sensor, start, length) of the longest dim run, ties by earliest start then sensor.
- `light_stable` lists (sensor, longest normal run length), zero when absent.
- `light_crossings` lists (sensor, minute) of bright minutes immediately preceded by covered nonbright minutes.
- `light_shocks` lists (sensor, minute, signed change) at jumps of magnitude at least 50 from the preceding covered minute exactly one minute earlier.
- `light_swing` lists (sensor, maximum lux minus minimum lux).
- `light_median` lists (sensor, lower median lux) over covered minutes, retaining repetitions.
- `light_dose` lists (sensor, first minute cumulative exposure reaches or exceeds 500) where reached, carrying totals across gaps.
- `light_windows` lists (sensor, start, exposure) for each sensor's highest exposure in three consecutive covered minutes, ties by earliest start.
- `light_plateaus` lists (sensor, start, end, lux) for constant runs at least five minutes long.
- `light_flashes` lists (sensor, start) for one-minute bright runs.
- `light_recovery` lists (sensor, minute) of the first normal minute directly after each bright run ending in an immediate normal reading.
- `light_overlap` lists (minute, tuple of sorted bright sensors) for minutes with at least two bright sensors.
- `light_peak` gives (minute, sum of lux across sensors) at the earliest maximum among covered minutes.
- `light_contrast` lists (minute, highest lux minus lowest lux) for minutes covered by at least two sensors.
- `light_unanimous` lists minutes when all observed sensors are covered and normal.
- `light_pairs` lists (smaller sensor, larger sensor, minutes simultaneously dim) for pairs with positive counts.
- `light_variation` lists (sensor, sum of absolute lux changes between consecutive minutes), skipping changes across gaps.
- `light_blackouts` lists (start, end) for maximal intervals with no coverage anywhere between the first and last covered minutes.
- `light_clean` lists sensors with no discarded row, no internal missing minute and only normal minutes.

## Exhibition loans

Each `(piece, museum, start, end, rate)` requests one piece for integer days from start inclusive to end exclusive, end greater than start, at a daily rate. Consider requests by descending rate, then shortest duration, then smallest index. Accept unless a previously accepted request overlaps in time and shares the piece or the museum. Touching endpoints are allowed. At rejection, blockers are all such previously accepted conflicts. Treat duplicate requests separately. Reports use accepted loans unless stated otherwise. A schedule orders one piece's or museum's loans by start.

- `loan_awards` lists accepted indices in consideration order.
- `loan_denials` lists (rejected index, tuple of blocker indices in consideration order).
- `loan_causes` lists (rejected index, reason), using strings `piece`, `museum` or `both` for resources shared with blockers collectively.
- `loan_pressure` lists (blocker index, requests blocked) for positive counts by decreasing count then index.
- `loan_lost` totals rate times duration over rejected requests.
- `loan_value` totals rate times duration over accepted loans.
- `loan_calendar` lists (day, tuple of sorted active indices) on occupied days.
- `loan_daily` lists (day, sum of active rates) on occupied days, including zero sums.
- `loan_high` gives (day, active count) at the earliest maximum on occupied days.
- `loan_richest` gives (index, rate times duration) of the most valuable loan, ties by smaller index.
- `loan_piece_days` lists (piece, total days) for pieces loaned, by decreasing days then piece.
- `loan_spend` lists (museum, total cost) for museums receiving loans.
- `loan_tours` lists (piece, tuple of museums in schedule order) for each piece loaned, keeping repeats.
- `loan_changes` lists (piece, previous index, next index) for schedule neighbors with different museums and no gap.
- `loan_gaps` lists (museum, start, end) for positive internal gaps in museum schedules.
- `loan_idle` totals days in positive internal gaps in piece schedules.
- `loan_streaks` lists (museum, longest uninterrupted occupied length in days) for each museum receiving loans.
- `loan_loyalty` lists (piece, museum, loan count) for pairs with multiple loans.
- `loan_excluded` lists requested pieces with no accepted loan.
- `loan_partial` lists museums with both accepted and rejected requests.
- `loan_split` lists rejected indices having at least two distinct blockers.
- `loan_festival` lists (start, end) for maximal consecutive spans with at least two active loans each day.
- `loan_switches` lists (day, museum, outgoing piece, incoming piece) for gapless museum schedule neighbors with different pieces.
- `loan_repeats` lists indices where the piece returns to a museum after visiting at least one different museum since its last visit there.
- `loan_rivals` lists (smaller museum, larger museum, number of distinct pieces loaned to both) for pairs sharing any pieces across time.
- `loan_unopposed` lists accepted indices with no conflicting request anywhere else in the input, including rejected requests.
