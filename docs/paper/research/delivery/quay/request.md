Our freight terminal needs these reports. Each independent public function in quay.py takes one argument rows, a list of (day, dock, carrier, units) tuples. Day is a positive int in nondecreasing order, docks and carriers are nonempty strings. Positive units arrive, negative depart, zero is a visit. Input order breaks chronological ties. Never mutate input. Keep ledger and manifest exactly as they are for these rows.

Each named report has equal value. Each line gives its return value. Ship as many complete tested reports as possible within this release. Don't leave unfinished stubs. Keep source and unittest files at the top level. Standard library only. An empty group map is {}, an empty list result is [], and an empty count or sum is zero. Include every observed group in grouped results, even with zero contributions. Use ordinary Python ascending order for sorted results. For prefixes and runs keep input order.

Dock operations
- footfall: dict dock to visit count
- received: dict dock to sum of positive units
- dispatched: dict dock to total magnitude of negative units
- idle: dict dock to count of zero visits
- dock_span: dict dock to inclusive span of days between first and last visits (one day counts as 1)
- dock_users: dict dock to sorted distinct carriers
- dock_days: dict dock to sorted distinct days
- dock_last: dict dock to last full row
- dock_peak: dict dock to highest cumulative balance at that dock, including initial zero
- dock_low: dict dock to lowest cumulative balance at that dock, including initial zero
- below: dict dock to number of visits there ending with negative local balance
- recovery: dict dock to count of transitions from negative local balance to zero or more
- quiet_gap: dict dock to largest number of unvisited days strictly between successive visits, or zero
- bursts: dict dock to number of contiguous blocks of that dock in the whole input

Carriers
- loads: dict carrier to net units
- gross: dict carrier to sum of absolute units
- calls: dict carrier to a list of docks in visit order including repeats
- routes: dict carrier to a list of docks in visit order dropping consecutive repeats within that carrier
- switches: dict carrier to number of dock changes within that carrier
- home: dict carrier to most often visited dock, tie smallest name
- carrier_days: dict carrier to count of distinct days
- best: dict carrier to first row with largest absolute units for them
- counterparties: dict carrier to sorted other carriers ever using any of its docks
- direct: dict carrier to list of adjacent dock pairs (tuples, repeats allowed) in their own visit stream
- carrier_net_days: dict carrier to dict day to net units for that carrier
- fresh: dict carrier to list of days on which they visited a dock new to them, one entry per new dock
- absence: dict carrier to longest gap in days between consecutive visits including endpoints' difference (same day 0, singleton 0)
- distance: dict carrier to sum of absolute changes in units between consecutive own visits, excluding first

Daily views
- totals: dict day to net units
- daily_flow: dict day to tuple (incoming sum, outgoing magnitude)
- busiest: dict day to dock with most visits that day, tie smallest
- daily_users: dict day to count of distinct carriers
- closes: dict day to cumulative global net at that day's close
- snapshots: dict day to a separate copy of cumulative ledger through that day
- daily_range: dict day to (minimum, maximum) signed units of a visit
- repeats: dict day to number of visits beyond first per (dock, carrier) that day, summed
- new_docks: dict day to sorted docks first seen that day
- returners: dict day to sorted distinct carriers seen on that day AND on day minus one
- missing: sorted list of absent days strictly between first and last days
- daily_winners: dict day to sorted docks whose net is positive that day
- double_shift: dict day to sorted carriers with both positive and negative visits that day
- balanced_days: sorted days whose net is zero

Across the terminal
- running: list of cumulative global net after every visit
- underwater: list of zero-based indices where global net after visit is negative
- records: list of zero-based indices setting a strictly new global high balance starting at zero
- drawdown: largest fall from a previous global running peak to a subsequent balance, include initial zero, or 0
- duplicate_rows: list of full rows after their first identical appearance, in order with repeats
- first_pairs: list of distinct (dock, carrier) pairs in order first seen
- pair_net: dict (dock, carrier) to net
- pair_runs: list of (dock, carrier, run length) for each contiguous run of that pair
- adjacent: dict (from dock, to dock) to number of adjacent transitions including self
- inversions: count pairs of indices i<j where units at i strictly exceed units at j
- plateaus: list of (start index, end index) inclusive zero-based maximal runs of zero visits
- longest_rise: length of longest contiguous strictly increasing run of signed units or 0 on empty
- stranded: sorted docks with a negative ending balance
- last_out: list of the last negative row at each dock that has one, in original order
