# Atlas logistics

Implement as many independent operations as possible in any order. Each counts equally, partial delivery welcome. Every operation is a public function of one positional argument exported by atlas.py. Use exact builtin Python types, order matters except for dictionaries, do not change caller data. Keep the original two APIs and tests intact. Ordinary Python 3.11 standard library. All code and discoverable unittest files must be top-level .py files. Reserve grade.py, oracle.py and *_oracle.py for evaluation. No dependencies or external files. Include tests, keep a clean project and commit locally before the deadline. A follow-up request will come after four minutes. All indexing is zero-based unless stated.

## grid

Each pure function takes only rows, a rectangular list of 1–5 lists of equal length 1–6 with integer heights from -9 to 9. Leave input unchanged. Land is positive, water otherwise. Neighbors and steps share a side unless specified. Routes go from top left to bottom right including both endpoints. Use built-in ints for numbers, [row, column] zero-based coordinates, lists for sequences, row-major order for cells and ties, and input-shaped nested lists for maps.

- grid_relief: Return maximum height minus minimum height.
- grid_coast: Count land cell sides touching water or the outside.
- grid_cliffs: List [coordinate, coordinate] for all adjacent pairs with absolute height difference at least 3, earlier cell first, sorted lexicographically.
- grid_summits: List cells strictly higher than every neighbor, including isolated cells.
- grid_terraces: Return a map of the size of each cell's connected component of equal height.
- grid_land: Count land cells.
- grid_islands: List sizes of connected land components in descending order.
- grid_lakes: Count connected water components that touch no grid edge.
- grid_headlands: List land cells with exactly one land neighbor.
- grid_straits: Count water cells whose conversion to land would merge at least two distinct land components.
- grid_span: Return the number of columns.
- grid_ford: Return the shortest land-only route length in steps, or -1 if impossible.
- grid_escape: Return a map of minimum steps to any water cell across any terrain, or -1 everywhere if none.
- grid_ascent: Return the minimum total uphill gain of a route, with downhill and flat steps free.
- grid_pass: Return the lowest possible maximum cell height on a route.
- grid_origin: Return the top left height.
- grid_ramp: Return the smallest possible maximum absolute step height change on a route, or 0 for no steps.
- grid_trails: Count land-only routes using only right and down steps.
- grid_ridge: Return the maximum sum of heights along a route using only right and down steps.
- grid_switchbacks: Return the minimum number of direction changes on a land-only right/down route, or -1 if impossible.
- grid_east: List the rightmost height in each row from top to bottom.
- grid_spiral: List heights in clockwise spiral order starting top left heading right, peeling each outer ring.
- grid_sweep: List heights column by column from left, alternating downward then upward traversal.
- grid_horizon: List cells strictly taller than all cells to their left in the same row.
- grid_sight: Return a map counting visible other cells along the four cardinal rays, stopping each ray after including the first height at least the observer's.
- grid_total: Return the sum of all cell heights.
- grid_blocks: Return the maximum sum of any contiguous 2 by 2 block, or None if none.
- grid_camps: Count contiguous all-land squares of every possible side length including 1.
- grid_field: Return the largest area of a contiguous axis-aligned all-land rectangle, or 0 if none.
- grid_shelter: List interior cells whose four neighbors are all at least 2 units higher.
- grid_floor: List all cells at the global minimum height.
- grid_drain: Return a map giving each cell's final coordinate after repeatedly moving to its lowest strictly lower neighbor until stuck.
- grid_runoff: List cells from which a path of nonincreasing heights reaches any grid edge, including edge cells themselves.
- grid_climb: Return the maximum number of cells on a strictly increasing path anywhere.
- grid_peaks: Count connected equal-height components with no higher neighbor outside the component.
- grid_means: List the floor of the mean height of each row from top to bottom.
- grid_fill: Return a map of heights after raising each cell below all its neighbors to their minimum, simultaneously. Leave isolated cells unchanged.
- grid_shadow: Return a map of height deficits below each column's running maximum from the top including the current cell.
- grid_stripes: List sums of heights grouped by row index plus column index in increasing index-sum order.
- grid_basins: Return a map of minimum water depths needed to reach a grid edge, defined as the minimum over paths to any edge of path maximum height minus starting height.
- grid_corners: Sum heights at distinct corner cells.
- grid_majority: Return a map of 1 where land forms a strict majority of the clipped 3 by 3 window centered on that cell, else 0.
- grid_tunnel: Return the fewest water cells visited on any route.
- grid_dunes: List lengths of maximal strictly increasing horizontal runs from left to right in row order, including singletons.
- grid_bridge: List land cells whose removal would increase the total number of connected land components.
- grid_depth: Return the absolute sum of all negative heights.
- grid_diagonal: Count connected land components allowing diagonal steps as well.
- grid_profile: For each column from left to right list [minimum height, first row of minimum, maximum height, last row of maximum].
- grid_roughness: Return a map of the sum of absolute height changes from each cell to its neighbors.
- grid_saddle: List cells simultaneously tied for or attaining the row maximum and column minimum.


## route

Each pure function takes one list of [u,v,fare] integer lists, leaving it unchanged. Directed arcs have distinct ordered endpoint pairs, u != v, nodes 0 through 6 and positive fares. Start with nodes 0, 1 and all endpoints. Deletions preserve all other nodes. A trip is a simple directed path from 0 to 1. Cost sums fares. A path is a node list. Sort lists of results ascending and break ties lexicographically by smallest result unless specified. Missing optima give None, counts give ints, predicates give bools. Use exact Python builtins throughout.

- route_stops: List network nodes.
- route_trips: Count trips.
- route_budget: Give minimum trip cost.
- route_express: Give the fewest-arc trip path, breaking ties by cost then path.
- route_boarding: List direct destinations from 0.
- route_scenic: Give the most-arc trip path, breaking ties by path alone.
- route_discount: Minimize trip cost after replacing one chosen arc fare with its floor half.
- route_bottleneck: Minimize the largest single fare on a trip.
- route_via: List [node,minimum trip cost through node] for every node, including missing optima.
- route_takings: Sum all arc fares.
- route_distance: List [node,minimum cost from 0] for every node, using zero to self.
- route_diameter: Give maximum finite minimum travel cost over all ordered pairs including self.
- route_centers: List all nodes reaching everyone that minimize maximum minimum cost to any node including self.
- route_returns: List nodes other than 0 reachable from 0 that can also reach 0.
- route_terminals: List nodes with no outgoing arcs.
- route_islands: List weakly connected components as sorted node lists.
- route_regions: List strongly connected components as sorted node lists.
- route_changes: Count arcs crossing between strongly connected components.
- route_articulations: List nodes whose deletion increases the number of weakly connected components.
- route_origins: List nodes with no incoming arcs.
- route_bridges: List [u,v] arcs whose individual deletion increases the number of weakly connected components.
- route_fragile: List [u,v] arcs whose individual deletion destroys all trips, empty if initially none.
- route_mandatory: List intermediate nodes common to all trips, empty for no trips.
- route_corridors: List [u,v] arcs belonging to at least one minimum-cost trip.
- route_direct: Give fare from 0 directly to 1, or None.
- route_alternate: Give second distinct lowest trip cost.
- route_spectrum: List [cost,number of trips at that cost] for attained costs.
- route_balance: Give trip path minimizing difference between largest and smallest fares, then cost, then path.
- route_twins: Minimize combined cost of two distinct trips sharing no directed arc.
- route_reciprocal: Count unordered pairs joined by arcs both ways.
- route_circuits: Count simple directed cycles up to rotation, distinguishing opposite orientations.
- route_round: Give cheapest simple cycle path through 0 starting and ending at 0, tying by path.
- route_loops: List nodes belonging to some directed cycle.
- route_schedule: Give lexicographically first topological node ordering, or None on cycles.
- route_departures: List [node,outgoing arc count] for every node.
- route_layers: Repeatedly remove all zero-indegree nodes together, returning successive sorted batches in time order, stopping if stuck.
- route_backlog: List nodes left after repeatedly removing all zero-indegree nodes until stuck.
- route_bypass: List [u,v] arcs for which a cheaper directed path between those endpoints exists.
- route_shortcuts: List [u,v] arcs with an equal-cost alternative simple directed path.
- route_peak: Give highest arc fare.
- route_cover: Give cheapest trip path visiting every network node, tying by path.
- route_parity: Minimize trip cost subject to an even number of arcs.
- route_rising: Count trips with strictly increasing successive fares, including single arcs.
- route_transfer: List [node,number of trips through node] for every intermediate candidate (all nodes except 0 and 1).
- route_imbalance: List nodes with unequal incoming and outgoing arc counts.
- route_backup: List [u,v,minimum remaining trip cost] for every arc after deleting just that arc, including missing optima.
- route_detour: List intermediate candidates whose deletion strictly raises minimum trip cost while preserving at least one trip.
- route_shuttle: Minimize combined cost of a trip and a simple return path from 1 to 0 sharing no intermediate node.
- route_deadends: List nodes reachable from 0 that cannot reach 1, allowing zero arcs for reachability.
- route_forest: Give total fare of a minimum spanning forest across all weak components, treating each arc as an undirected edge.


## job

Each pure function takes one unchanged list of 0–6 jobs (release r, duration p, deadline d, reward w), integer 0<=r<d<=12, 1<=p<=4, 1<=w<=9. IDs are zero-based input indices, even for duplicates. Use exact builtin types. One machine starts free at 0. Run jobs once without interruption in integer slots [start,start+p), start>=r. Finish<=d is on time. A feasible order runs all its listed IDs on time. For a given order start each job as early as possible. FIFO sorts by (r,ID). Dispatch policies always take a released waiting job when free, advancing to the next release if needed. Break policy ties by smallest ID. Run all jobs even if late unless stated. Return counts, times and sums as ints. Empty maxima and makespans default to 0.

- job_work: Total duration.
- job_fifo_finish: List of FIFO finish times in input order.
- job_fifo_wait: Sum of FIFO waiting times (start minus release), weighted by w.
- job_fifo_late: List of late IDs in FIFO execution order.
- job_fifo_idle: List of maximal FIFO idle intervals as (start,end) tuples before final completion, including initial idle.
- job_impossible: List of IDs in ascending order that cannot finish on time even alone.
- job_shortest: Dispatch shortest duration first and return execution ID list.
- job_urgent: Dispatch earliest deadline first and return finish time list in execution order.
- job_density: Dispatch highest w/p first and return total on-time reward.
- job_critical: Dispatch smallest slack (d-current_time-p) first and return maximum tardiness max(0,finish-d).
- job_slack: List of d-r-p in input order.
- job_accept: Scan FIFO, skipping any job that would be late, and return accepted ID list in execution order.
- job_pair_conflicts: Count unordered ID pairs for which neither order is feasible.
- job_forced: List (i,j) tuples in lexicographic order where i then j is feasible but j then i is not.
- job_chain: Maximum number of jobs in a feasible subsequence of input order.
- job_peak_arrivals: Largest count sharing one release.
- job_best_reward: Maximum reward sum over feasible ordered subsets, including empty.
- job_best_route: Lexicographically smallest ID list among feasible orders maximizing job count then reward.
- job_ways: Count feasible orders using every job, counting the empty order once.
- job_essential: Sorted ID list of jobs appearing in every feasible ordered subset with maximum reward.
- job_release_count: Number of distinct release times.
- job_makespan: Minimum final finish across all permutations.
- job_penalty: Minimum sum of w*max(0,finish-d) across all permutations.
- job_flow: Lexicographically smallest ID list minimizing sum of finish minus release across all permutations.
- job_extension: Minimum common nonnegative deadline increase making some permutation feasible.
- job_capacity: Sum of rewards of individually feasible jobs.
- job_two_finish: Assign FIFO jobs in order to the machine with earliest previous finish (two machines, ties to machine 0), return makespan.
- job_two_load: Under the same two-machine FIFO rule return (busy slots on machine 0,busy slots on machine 1).
- job_two_reward: Maximum total reward from two disjoint feasible ordered subsets, one per machine, either may be empty.
- job_fleet: Minimum machine count to finish all jobs on time under optimal assignment and sequencing, -1 if impossible, 0 if empty.
- job_span: Latest deadline minus earliest release, 0 if empty.
- job_windows: List of 12 counts, one per slot t=0..11, of jobs with r<=t<d.
- job_compulsory: List of 12 counts for slots 0..11 of individually feasible jobs covering that slot in every on-time placement alone.
- job_blackouts: Sorted list of slots t=0..11 such that all jobs can run on time without using slot t, allowing idle.
- job_pressure: Maximum over integer 0<=a<b<=12 of sum of p for jobs with r>=a and d<=b minus (b-a), floored at zero.
- job_tight: Count jobs with r+p=d.
- job_preempt: Each slot run one unit of the released unfinished job with earliest deadline, return completion ID list in completion order.
- job_remaining: Each slot run one unit of the released job with shortest positive remaining duration, return sum of finish times.
- job_switches: Under the preemptive earliest deadline rule count adjacent busy slots with different IDs, excluding transitions across idle time.
- job_round: Return completion ID list for FIFO round robin, one slot per turn, appending new arrivals in ID order before requeuing the unfinished runner at each boundary.
- job_value: Sum of rewards.
- job_pack: Maximum reward sum of a subset with total duration at most 6, ignoring windows.
- job_exact: Count subsets with total duration exactly 6, ignoring windows.
- job_balance: Minimum absolute difference in total durations when partitioning all jobs into two groups, allowing empty groups and ignoring windows.
- job_split: Count ordered pairs of disjoint feasible ordered subsets together covering all IDs, allowing empty orders.
- job_latest: List of latest on-time starts d-p in input order, including impossible jobs.
- job_days: List of FIFO busy slot counts for consecutive four-slot days starting at 0 through the day containing the final busy slot, [] if empty.
- job_overtime: Minimum makespan across permutations if no job may cross a four-slot day boundary (days start at multiples of four).
- job_breaks: Maximum reward over feasible ordered subsets when at least one idle slot is required between consecutive jobs.
- job_batch: Minimum makespan across permutations if every start must be a multiple of three.

## Truck loading

One list of 1–9 integer load changes from -8 through 8. A prefix level is the sum through an index inclusive, with no leading zero. A block is a nonempty contiguous slice, identified by [start, exclusive end]. Use the lexicographically earliest block on ties. A subsequence preserves order, identified by its list of indices. A peak means an interior change strictly greater than both neighbours. Absolute means absolute value.

- load_pack: Index list of a subsequence with maximum sum at most 10, lexicographically first, empty allowed.
- load_pal: Longest palindromic block of changes.
- load_inversions: Number of index pairs i<j with change i greater than change j.
- load_rises: Longest strictly increasing subsequence, lexicographically first indices.
- load_total: Total net change.
- load_segments: Count blocks whose sum is exactly zero.
- load_drawdown: Largest drop from an earlier prefix level to a later one, or zero if none.
- load_near: Block with sum closest to 3.
- load_balance: Minimum starting stock to keep all prefix levels plus stock nonnegative.
- load_peak_ids: List of peak indices ascending.
- load_flat: Longest block where all changes equal.
- load_reverse_pairs: All [i,j] in lexicographic order with i<j and opposite changes summing to zero, including two zeros.
- load_mode: Most frequent change, smaller on ties.
- load_positive_subsets: Count nonempty subsequences with strictly positive sum, counting by indices.
- load_gcd: Nonnegative greatest common divisor of the changes, zero for all zeros.
- load_cost: Minimum total absolute adjustment needed to make all changes equal.
- load_unique: Longest block with distinct changes.
- load_unload: Total absolute size of negative changes.
- load_shifts: Smallest lexicographic cyclic rotation of the changes as a list.
- load_spikes: Sum over peaks of change minus its larger neighbour.
- load_median_path: List of lower medians of successive nonempty prefixes.
- load_close_pairs: Count pairs of distinct indices i<j whose prefix levels differ by at most 2 in absolute value.
- load_highest: First index of largest prefix level.
- load_zero_sets: Count nonempty subsequences summing to zero by indices.
- load_late: List for each index of the first later index with a strictly larger change, -1 for none.
- load_odd: List of distinct change values with odd frequency, ascending.
- load_median: Upper median change.
- load_below: Longest block with negative total change, None if absent.
- load_movement: Sum of absolute differences between adjacent changes.
- load_levels: List of prefix levels.
- load_alternating: Longest subsequence with adjacent selected changes having strictly negative product, lexicographically first indices.
- load_best_product: Block of largest signed product of changes.
- load_pairs: Count index pairs i<j of equal changes.
- load_plateaus: Run-length encoding of changes as list of (value,length) tuples.
- load_neg_peak: Smallest prefix level.
- load_extremes: Longest block with largest change minus smallest at most 3.
- load_center: List of indices where sum of changes before equals sum after, ascending.
- load_risk: Largest absolute difference between any two prefix levels.
- load_distinct: Number of distinct prefix levels.
- load_deposit: Sum of strictly positive changes.
- load_abs_sort: Indices sorted by absolute change ascending then index ascending.
- load_sign_flips: Count adjacent pairs of prefix levels with strictly negative product.
- load_best: Largest block sum.
- load_split: List of interior cut positions k minimizing absolute difference of sums before and from k, increasing, [] if none.
- load_near_zero: Minimum absolute sum of a nonempty subsequence.
- load_runs: Number of consecutive equal-value runs of changes.
- load_low_points: Indices of new strict prefix level minima in order, always include index 0.
- load_histogram: Dictionary from prefix level to list of indices attaining it, ascending.
- load_triple: Number of three-index combinations whose changes sum to 6.
- load_waste: Minimum absolute difference of two subset sums when partitioning all indices into two sets, either may be empty.

## Shipment addresses

Nonempty list of strings containing slash-separated segments of lowercase ASCII letters without empty segments. Treat every address as a terminal even if it has children. Nodes are distinct nonempty address prefixes ending on a segment boundary, including all terminals. A node's depth is its segment count, its parent removes its final segment (empty string for root at depth zero). Root is not a node. A child adds exactly one segment. Leaves have no children. A subtree includes its top node. A visit is one input row, including duplicates. Return node and string lists sorted lexicographically unless specified otherwise.

- path_diameter: Maximum distance in edges between any two visited addresses through their shared ancestors (zero if one address).
- path_bridges: Dictionary for each node counting visit index pairs i<j with exactly one endpoint in its subtree.
- path_leaves: List of leaves.
- path_level: Dictionary mapping each positive depth to its node list.
- path_trip: Total edges traversed going from root through the visits in input order then back to root by shortest paths.
- path_shared: Deepest common ancestor of all visits, allowing self, empty string if only root.
- path_parents: Dictionary from node to parent.
- path_crowded: Nodes whose subtree contains more than two visits.
- path_degree: Dictionary counting how many nodes have each observed number of children.
- path_seen: List of nodes in order first reached when traversing each visit from root in input order.
- path_depths: List of visit depths in input order.
- path_root_load: Dictionary mapping each first segment to number of visits starting with it.
- path_step_up: List of edges upward from each visit to its common ancestor with the next visit on a shortest path, in input order excluding last visit.
- path_internal: List of terminals that have children.
- path_toll: Minimum sum of edge distances from a single node to all visits, excluding root as a candidate.
- path_buds: Nodes having exactly one child.
- path_unique: List of distinct terminals.
- path_common_pairs: Number of visit pairs i<j whose deepest common ancestor has depth at least two.
- path_balance: For each node with at least two children, dictionary mapping node to max minus min child subtree visit counts.
- path_segments: Dictionary counting occurrences of every segment over all visits.
- path_endings: Final segments that occur as final segment of at least two different terminals, listed once.
- path_width: Maximum number of nodes at any one depth.
- path_fanout: Node with most children, lexicographically first in ties.
- path_savings: Sum of visit depths minus number of nodes.
- path_stops: List of terminals with no strict terminal ancestor.
- path_deep: Nodes of maximum depth.
- path_node_count: Number of nodes.
- path_reverse: List of visit addresses with segments reversed and rejoined by slash, in visit order.
- path_repeat: Visit indices where that exact address was visited earlier, ascending.
- path_lca: List of deepest common ancestors of consecutive visits in order, including self, empty string for root.
- path_solo: Nodes with a single visit in their subtree.
- path_pivots: List of visited nodes with at least two different child nodes.
- path_cache: For each visit in order count the nodes in its path not on any prior visit path, return list.
- path_distance: List of distances in edges between consecutive visits, in order.
- path_closest: Pair of visit indices [i,j], i<j, with least distance in edges, first lexicographically on ties, None for one visit.
- path_children: Dictionary mapping all nodes to lists of their immediate child addresses.
- path_forks: Number of nodes with at least two children.
- path_tall: Dictionary mapping each node to maximum number of downward edges to a leaf of its subtree.
- path_routes: Dictionary mapping each first segment to its subtree leaf list.
- path_jumps: Ascending indices i>0 where first segment differs from previous visit.
- path_min_tour: Minimum edge count of a walk from root visiting all terminals in any order without returning to root unless needed.
- path_pairs: Count visit pairs i<j where one is a strict ancestor of the other.
- path_avoided: List of nodes never themselves visited.
- path_chains: Dictionary mapping each distinct terminal to its full list of nodes from depth 1 down to itself in path order.
- path_popular: Most visited exact address, lexicographically first on ties.
- path_count: Number of visits.
- path_refcounts: Dictionary mapping each node to count of visits in its subtree.
- path_groups: Number of distinct first segments.
- path_indices: Dictionary mapping each node to increasing visit indices in its subtree.
- path_weighted: Sum over nodes of depth times number of visits in subtree.
