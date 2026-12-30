# Folio • First release

Deliver as many correctly working library operations as possible in the time available. Each item has equal value. Any order and partial delivery are welcome. These are independent requests across four desks. Every named operation is a public function in folio.py accepting ONE positional list as its only argument. Additional top-level Python modules are fine. Use exact built-in return types as specified. Never change caller data. Dictionary order is irrelevant. All indexing is zero-based. Use Python ordering and case sensitivity unless specified. Keep old APIs and original tests intact. Include discoverable unittest coverage. Use top-level Python files only. No data files, external services or dependencies. Reserve oracle.py, grade.py and names ending in _oracle.py for the grader. Local Git commits are the only submissions. Leave a clean, working revision by the deadline. The follow-up request will appear at 240 seconds.

## Book crates

Each function takes one list of integer crate weights from 1 through 30 in arrival order. Leave the input unchanged. A cart holds up to 30 weight units with no limit on crate count unless specified. Each crate can be used once per packing. Indices start at zero. A span is a nonempty contiguous slice represented by the list [start, exclusive end]. A subsequence preserves order and may skip crates. Break ties by lexicographically smallest index list or span, then smallest weight if applicable, unless specified. Empty input gives zero for counts, totals and lengths, [] for list results, and None for a missing single index, weight or span. Explicit rules below take precedence.

- crate_min_carts: Return the minimum number of carts to carry everything, allowing arbitrary reordering.
- crate_balanced_split: Return the interior cut index minimizing the absolute difference of left and right totals, earliest on ties or None with fewer than two crates.
- crate_rising: Return the index list of a longest strictly increasing subsequence.
- crate_exact_groups: Count subsets of indices whose weights sum to 30, counting equal weights at different indices separately.
- crate_total: Return the sum of all weights.
- crate_best_load: Return the index list of a maximum weight subset fitting on one cart, indices ascending.
- crate_first_fit: Place each arrival on the earliest opened cart that fits, opening another if needed. Return lists of indices per cart in opening order.
- crate_longest_light: Return the longest span whose total is at most 30.
- crate_zigzag: Return the maximum subsequence length with nonzero adjacent differences alternating in sign, either sign first. A singleton qualifies.
- crate_heaviest: Return the largest weight.
- crate_double_carts: Return the minimum carts needed if each takes at most two crates and reordering is allowed.
- crate_drop_one: Return the index whose removal minimizes the number of adjacent strict descents in the remaining sequence, earliest on ties.
- crate_equal_sides: Return all indices in ascending order where weights strictly before and strictly after that index have equal totals.
- crate_manifest: Return a list of [weight, run length] lists encoding consecutive equal weights in arrival order.
- crate_inversions: Count pairs of indices i < j whose earlier weight is strictly greater.
- crate_distinct: Return the number of distinct weights.
- crate_next_heavier: For each index return the first strictly heavier index to its right or None, as a list in arrival order.
- crate_nearest_full: Return the span whose total is closest to 30, preferring smaller absolute error, then shortest length, then earliest start.
- crate_first_repeat: Return the earliest index whose weight appeared previously.
- crate_three_sum: Count triples of distinct indices i < j < k whose weights sum to 30.
- crate_running_room: Pack in arrival order using only the current cart, starting another on overflow. Return remaining capacity after each placement as a list.
- crate_peak_indices: Return ascending interior indices whose weight strictly exceeds both immediate neighbors.
- crate_duplicate_free: Return the longest span containing no repeated weight.
- crate_lower_median: Return the middle weight in sorted order, choosing the lower of the two middle weights for even sizes.
- crate_equal_split: Return whether all crates can be divided into two subsets of equal total weight, allowing empty subsets.
- crate_prefix_records: Return the list of weights strictly higher than every prior weight, including the first, in arrival order.
- crate_consecutive: Return the length of the longest span where each weight after the first is exactly one more than its predecessor.
- crate_mode: Return the most frequent weight, choosing the smallest on ties.
- crate_largest_jump: Return the greatest absolute difference between adjacent weights or zero for fewer than two crates.
- crate_rotated: Return the lexicographically smallest list obtainable by cyclically rotating the weights, including zero rotation.
- crate_unpaired: Return the distinct weights occurring an odd number of times, in order of first appearance.
- crate_exact_spans: Count spans with total weight exactly 30.
- crate_heavy_indices: Return indices with weight above 15 in ascending order.
- crate_smooth: Return whether all adjacent weights differ by at most five in absolute value, true for fewer than two crates.
- crate_pair_gap: Return the minimum distance in indices between two equal weights or None if all weights are distinct.
- crate_histogram: Return a list of 30 counts for weights 1 through 30 in ascending order, including zeros even on empty input.
- crate_mirror: Return whether the weights read identically backwards, true for empty input.
- crate_weighted_sum: Return the sum of each weight times its one-based position.
- crate_shortfall: Return the least nonnegative weight needed to bring the total to a multiple of 30, zero if already divisible.
- crate_count: Return the number of crates.

## Reading room reservations

Each function takes one list of (room, start, end) tuples and leaves it unchanged. Rooms are case-sensitive strings. Times are integers with 0 <= start < end <= 24. A row books hours start through end-1. Count duplicate rows separately. Indices start at zero. A profile is a list of 24 integers in hour order, including zeros. Runs are maximal contiguous stretches given as (start, end) tuples with exclusive end.

Use ascending Python order for lists and choose the smallest tied answer unless specified. Per-room results are dicts covering every room in the input, even when a value is zero or an empty list. Empty sums and counts are zero. Return None for a missing single choice, [] for no list matches and {} for no dict keys. The 24 hours still exist for empty input.

- slot_conflict_runs: Per room, list runs with at least two bookings in each hour.
- slot_peak_rooms: List (hour, rooms) tuples for all hours tied for most distinct occupied rooms, with rooms a sorted list of distinct names. Omit hours with no bookings.
- slot_clusters: Per room, list groups of row indices connected transitively by shared booked hours. Include singletons, sort indices within groups and sort groups lexicographically.
- slot_count: Count all rows.
- slot_gaps: Per room, list unbooked runs strictly between booked hours.
- slot_pair_hours: Sum the number of shared hours over all unordered pairs of distinct row indices in the same room.
- slot_parallel: Profile of distinct occupied room counts.
- slot_start_counts: Profile of counts of bookings starting at each hour.
- slot_longest_gap: Choose the longest run when no room is booked anywhere in the day, including day edges.
- slot_greedy: Per room, scan rows by (end, start, index), accepting each that shares no hour with previously accepted rows in that room. List accepted indices in scan order.
- slot_rooms: List distinct rooms.
- slot_load: Per room, give the profile of booking counts.
- slot_spare: Profile of counts of unbooked rooms among rooms in the input.
- slot_peak_hour: Choose the hour with most simultaneous bookings across all rooms, requiring at least one booking.
- slot_duration: Sum row durations in hours.
- slot_idle: Per room, count unbooked hours across the day.
- slot_noon: List indices of rows booking hour 12.
- slot_solo: List indices of rows sharing no hour with any other row in their room.
- slot_stack: Per room, give the maximum number of simultaneous bookings.
- slot_handoffs: List ordered index pairs (i, j) in the same room with row i ending when row j starts.
- slot_conflict_pairs: List index pairs (i, j) with i < j booking a shared hour in the same room.
- slot_busy: Count hours with at least one booking anywhere.
- slot_totals: Per room, sum row durations in hours.
- slot_starts: List distinct start times.
- slot_last: Choose the latest end time.
- slot_first: Choose the earliest start time.
- slot_cover: Per room, count hours with at least one booking.
- slot_merged: Per room, list booked runs, merging touching bookings.
- slot_double: Count (room, hour) pairs with exactly two bookings.
- slot_active: Profile of total simultaneous booking counts across all rooms.
- slot_histogram: Map each observed duration in hours to its row count.
- slot_unique: List distinct row tuples.
- slot_duplicates: List indices whose exact row tuple appeared earlier in input order.
- slot_earliest: Choose the row index with earliest start, breaking ties by shortest duration then lowest index.
- slot_longest: Choose the longest row tuple by duration, breaking ties by tuple order.
- slot_churn: Choose the boundary time from 0 through 24 with most booking starts plus ends, requiring at least one event.
- slot_contained: List indices whose interval is strictly contained in another row in their room. One endpoint may coincide, never both.
- slot_empty_hours: List hours with no bookings anywhere.
- slot_popular: Choose the room with most rows.
- slot_four: Per room, list all start hours for four consecutive unbooked hours finishing by time 24.

## Titles

Each function takes one list of nonempty strings, possibly empty, and leaves it unchanged. Raw titles are the original strings. Words are the tokens of a raw title's Python `casefold().split()`, retaining punctuation. A key joins those words with single spaces. Whitespace-only titles have the empty key and zero words. Positions start at zero. Unless specified, lists retain input order and duplicates, distinct values keep first occurrence order, and ties favor the earliest occurrence. Missing single selections return `None`, empty collections return `[]` or `{}` as appropriate, and empty counts and lengths are zero.

- title_cover: Return the shortest contiguous list of raw titles containing every distinct key.
- title_stair: Return the longest contiguous list of keys whose word counts strictly increase at each step.
- title_echo: Return the longest nonempty prefix of the key list also occurring as a proper suffix, allowing overlap.
- title_index: Map each word to the list of title positions containing it, once per position.
- title_rows: Count raw titles.
- title_links: Return a list of tuples (i, j) for i < j sharing at least two distinct words, sorted by i then j.
- title_runs: Return a list of tuples (key, run length) for maximal consecutive runs of equal keys.
- title_gaps: Map each repeated key to its largest difference between successive occurrence positions.
- title_keys: Return the list of keys.
- title_anagrams: Group raw titles by equal sorted word lists, retaining word multiplicity. Return only groups of size at least two as a list of lists in group discovery order.
- title_signature: For each title return its first word appearing in no other title, or None, as a list.
- title_breaks: Return positions i > 0 where the key is lexicographically smaller than the preceding key.
- title_unique: Return the list of distinct keys.
- title_mirror: Return positions whose nonempty word list reads the same in reverse.
- title_neighbors: Return the list of common word counts for consecutive pairs of titles, counting distinct words only.
- title_leaders: Map each first word to the list of raw titles starting with it, skipping wordless titles.
- title_common: Return a sorted list of distinct words present in every title, or [] for no titles.
- title_mode: Return the most frequent key.
- title_late: Return raw titles at the last occurrence of each key, ordered by those positions.
- title_fresh: For each title count distinct words unseen in all earlier titles and return the list of counts.
- title_bigrams: Return a list of adjacent word tuples (left, right) within titles, in reading order, including overlapping pairs.
- title_widths: Return the list of raw string lengths.
- title_prefix: Return the longest character prefix shared by all keys, or the empty string for no titles.
- title_catalog: Return raw titles sorted stably by key after dropping one initial word if it is a, an or the, rejoining with single spaces.
- title_collisions: Return distinct keys represented by at least two different raw strings, in first key occurrence order.
- title_histogram: Map word counts to numbers of titles with that count.
- title_longest: Return the raw title with the most words.
- title_tokens: Return the flattened list of words in reading order.
- title_clean: Return raw titles with all whitespace runs collapsed to single spaces and outer whitespace stripped, preserving case.
- title_vocabulary: Count distinct words across all titles.
- title_singles: Return raw titles whose key occurs exactly once.
- title_empty: Return positions with an empty key.
- title_ends: Return a list of last words, using None for wordless titles.
- title_first: Map each key to its first position.
- title_digits: Return raw titles containing at least one ASCII digit.
- title_repeat: Return positions with at least one word repeated within that title.
- title_initials: Return a list of strings formed by concatenating the first character of each word in each title.
- title_sorted: Return whether keys are in nondecreasing lexicographic order, true for an empty list.
- title_mass: Sum the character lengths of all words including repetitions.
- title_reverse: Return the list of keys with word order reversed within each key.

## Accounts

Use the original numeric list of (branch, ref, amount) postings. Amounts are signed integer cents. A charge is positive and a credit negative. A prefix balance is the sum through a posting inclusive. All outputs are lists or dictionaries when stated. Keep duplicates and zero totals unless specified. Index outputs refer to original positions.

- fee_crossings: dict per branch listing indices where its running total changes directly from strictly positive to strictly negative or vice versa. Include empty lists for observed branches.
- fee_max_block: largest sum of a contiguous nonempty slice of amounts, 0 on empty input.
- fee_last_clear: dict per branch giving last index where that branch's running total became or stayed zero on its posting, -1 if never.
- fee_spread: dict per reference of maximum amount minus minimum amount.
- fee_credits: sum of absolute credit values.
- fee_pair: dict mapping each (branch, ref) to its net total.
- fee_switches: list of indices after the first whose branch differs from the previous one.
- fee_runs: list of (branch, sum of amounts) per consecutive same-branch run.
- fee_high: highest amount or None if empty.
- fee_common: sorted list of refs appearing in every observed branch, [] if empty.
- fee_first: dict mapping each branch to the first ref it saw.
- fee_repeat: list of indices where the complete row has appeared earlier.
- fee_net: sum of all amounts.
- fee_rank: list of branches sorted by descending net total, ties ascending branch.
- fee_counts: dict mapping amount to number of occurrences.
- fee_flat: list of refs for zero rows in order.
- fee_large: list of rows with absolute amount at least three, in order.
- fee_open: sorted list of (branch, ref) keys with positive net.
- fee_exposure: sum of the positive per-branch net totals.
- fee_balances: list of global prefix balances after each posting.
- fee_min_prefix: lowest global prefix balance including initial zero.
- fee_peak: index where the global prefix balance first reaches its highest post-row value, -1 for no rows.
- fee_mirror: list of original tuples in reverse order.
- fee_daily: dict mapping ref to list of its signed amounts in order.
- fee_polarity: list of 1 for charges, -1 for credits, 0 otherwise.
- fee_unique: list of distinct complete rows in first appearance order.
- fee_reversed: list of indices whose exact pair and negated amount have appeared earlier. Ignore zero.
- fee_total: count of postings.
- fee_branches: sorted list of distinct branches.
- fee_heaviest: first row with largest absolute amount, None on empty.
- fee_refs: number of distinct refs.
- fee_last: dict mapping each ref to its last branch.
- fee_touched: dict per branch of sorted distinct refs.
- fee_positive: sum of charges.
- fee_zero: number of zero postings.
- fee_is_sorted: bool that amounts never decrease across the entire input.
- fee_unpaid: sorted list of branches with positive net total.
- fee_amounts: list of all amounts in order.
- fee_single: sorted list of refs appearing exactly once.
- fee_equal: bool that every observed branch ends with net zero. True on empty.
