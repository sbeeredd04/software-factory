# Coil planning queries

Add `coil.query(name, data)` to the Python 3.11 package using the standard library. Each request is independent of inventory and every other call. Return the specified JSON value without modifying the argument. Return Python `None` (JSON null) for an unknown name. Each heading below gives the exact name, followed by the **one JSON array** passed as data. For example `coil.query("clean", [8, [[2,5]]]) == [[0,2],[5,8]]`.

Inputs follow the contracts. All numbers are integers. Lengths, capacities and durations are positive, counts and times nonnegative, intervals half-open [start,end) with start < end. Use zero-based indices, ascending order and ordinary lexicographic comparison of strings and arrays. Return arrays as lists. Lists may be empty unless stated. Small exhaustive searches are acceptable. Search problems have at most eight choices/items per list unless specified. References to indices are valid. Costs, weights and waste are nonnegative.

A few example calls illustrate the conventions.

```python
coil.query("seam", [10, [], 3, 6]) == [4]
coil.query("bins", [8, [4, 4, 3], 1]) == [[0], [1, 2]]
coil.query("shade", [[["X", "Y", 2], ["Y", "Z", 2], ["Z", "X", 3]], "X", "Z"]) == ["X", "Y", "Z"]
coil.query("folds", [[1, 2, 3, 4, 5], [2]]) == [5, 5, 5]
coil.query("trolley", [["S0", "0E"]]) == [0, "DR"]
```

### clean [length, defects]
Defects are intervals along a roll, possibly outside its ends or overlapping. Return all maximal undamaged intervals within [0,length), ordered by start.

### panel [grid]
A nonempty rectangular array of nonempty strings has "." for intact cloth and "#" for damage. Find the largest area axis-aligned rectangle of intact cells. Return the least [top,left,bottom,right] among ties with bottom and right exclusive, or null if no intact cell exists.

### plaid [length, defects, width, repeat, phase]
Fit the most nonoverlapping intact pieces of the same width along a roll. Start positions must be congruent to phase modulo positive repeat. Defects follow clean. Return the least sorted array of starts. Length at most 100.

### seam [length, forbidden, minimum, maximum]
Divide the entire roll into pieces of integer lengths between minimum and maximum inclusive. No internal cut position can belong to any forbidden interval. Return the fewest internal cuts as an ascending list of positions, least list on ties, or null if impossible. Length at most 50.

### bins [capacity, pieces, kerf]
Pack all piece lengths into identical rolls. Each roll pays kerf units of waste between consecutive pieces only. Minimize the number of rolls. Return a list of lists of piece indices, sorting within each roll then sorting rolls lexicographically. Return the least such optimal list, or null if impossible.

### splice [target, overlap, stock]
Stock records are [length,cost]. Buy each at most once. Joining k positive-count rolls loses (k-1)*overlap total length. Each roll is longer than overlap. Meet or exceed positive target by minimizing cost, then excess length, then count, then ascending index list. Return that list or null.

### blades [initial, jobs, costs]
Jobs are blade type indices, each job performed exactly once. Starting at type initial, a change from a to b costs costs[a][b] in a square matrix (diagonal zero). Return [minimum_total_cost, least_job_index_order]. No return trip.

### shares [supply, demands]
Distribute min(supply,sum(demands)) units among positive integer demands without exceeding any demand. Maximize lexicographically the sorted ascending array of exact fulfilled fractions (allocation/demand), then choose the least allocation in original order. Return that allocation. Supply at most 14.

### loom [jobs]
Jobs are [start,end,value] with positive value. Choose nonoverlapping jobs for one loom maximizing total value, then minimizing job count, then minimizing the chronological array of job indices lexicographically. Return that array.

### shade [edges, source, goal]
Edges are [from,to,difference] between string dye labels. Use an undirected simple graph with nonnegative differences and at most eight labels. Return the path of labels from source to goal minimizing maximum edge difference, then total difference, then hops, then path lexicographically. Return [source] for equal endpoints and null for no path.

### finish [durations, dependencies]
Dependency pairs [i,j] require job i to finish before j starts. Jobs can start at time zero, run in parallel without limit and start as soon as all prerequisites finish. Return earliest finish times in job index order or null if any cycle exists.

### twins [front, back]
Equal-size lists of [width,shade_number] describe two sets of panels. Pair each front with a distinct back. Discrepancy is absolute width difference plus twice absolute shade difference. Minimize worst discrepancy, then total discrepancy, then list of assigned back indices in front order. Return that list.

### bath [capacity, tolerance, lots]
Lots are [weight,shade_number,value]. Pick a single batch within capacity whose shade range (max minus min) is at most tolerance. Maximize total value, then total weight, then choose the least ascending index list. Return that list. Empty batch allowed, values nonnegative.

### portions [units, weights]
Divide units in proportion to positive weights (nonempty). Floor each exact quota, then give one extra to each of the largest fractional remainders until all units are assigned. Lower index wins ties. Return counts in input order.

### depot [deliveries]
Deliveries are [position,weight] on a line with integer positions (possibly negative) and positive weights. Minimize sum of weight times distance to an integer depot. Return [leftmost_optimum,rightmost_optimum,minimum_cost], or null for no deliveries.

### shrink [target, stages]
Find the smallest whole starting length producing at least positive target after all stages. Each stage [p,q,trim] transforms x to max(0,floor(x*p/q)-trim), with 0 < p <= q and nonnegative trim. Return the starting length.

### repairs [faults, patches]
Faults are integer points. A patch [start,end,cost] fixes every point in its interval. Cover every fault, minimizing total nonnegative cost, then patch count, then ascending patch index list. Return that list or null.

### carousel [size, bookings]
Positions 0 through size-1 form a ring. Each booking [start,length,load] adds positive load to length consecutive positions beginning at start and wrapping as needed, length at most size. Find the longest circular run of positions attaining the global maximum total load. Return [peak,least_start_for_that_length,length]. For a uniform ring start at zero. Size 1 to 100.

### queue [head, requests]
A shuttle on a line starts at integer head. Visiting a request consumes the absolute distance from current position in time, with no service delay. Each request [position,deadline] must be visited explicitly by its inclusive deadline. Return the order of request indices minimizing final time, then lexicographically least order, or null. No return trip.

### reconcile [planned, actual]
Both lists hold string color codes which may repeat. Return the longest list of [planned_index,actual_index] pairs matching equal colors, with both indices strictly increasing. Break ties by least list of pairs.

### recipe [orders, rules]
Orders are [material,quantity] pairs. A rules dictionary maps each composite string material to a list of [ingredient,quantity_per_unit]. Expand and aggregate all quantities into a dictionary of raw materials (those without a rule). Ignore zero quantities, omit zeros, and return null if a positive expansion reaches a cycle. Empty rules for a composite consume no raw material.

### trolley [grid]
A rectangular array of strings contains one S, one E, blocked "#" and digits 0 to 9. From S reach E in orthogonal moves, paying the entered digit as cost, zero at S and E. Minimize total cost, then steps, then direction string lexicographically (D down, L left, R right, U up). Return [cost,direction_string] or null if unreachable.

### folds [strip, cuts]
Each strip entry is a positive stack height. For each cut k in turn fold the first k current stacks rightward over the remaining stacks. Reverse the prefix, align its first entry with the first suffix entry and add heights pairwise, keeping any overhang to the right. Each cut is strictly inside the current strip. Return the final array of heights.

### stencil [fabric, pattern]
Nonempty rectangular arrays of nonempty strings use "." and "#". Rotate the pattern clockwise by 0, 90, 180 or 270 degrees and place it fully within fabric. Each unequal cell costs one. Return the least [cost,degrees,top,left] or null if it cannot fit.

### dryer [jobs]
Each job needs [wash_time,dry_time] in that sequence, both positive. One washer and one dryer each process one job at a time, running concurrently in the same chosen job order. Each operation starts as early as possible from time zero. Jobs can wait between machines. Return the least [last_dry_finish,sum_of_dry_finish_times,job_index_order] across all permutations. Both times are zero for no jobs.

### rush [jobs]
Each job [release,duration,due,weight] runs without interruption once on a single machine. Choose a permutation and start each job at the later of its release and the previous finish (initially zero). Lateness penalty is weight times max(0,finish-due). Return the least [total_penalty,final_finish,job_index_order]. Final finish for no jobs is zero.

### roster [limits,eligible]
Each worker can take at most limits[worker] shifts in total. Each shift lists its eligible worker indices. Assign exactly one eligible worker to each shift in input order. Consecutive shifts must have different workers. Minimize the sum of squared shift counts over workers, then the array of assigned worker indices in shift order. Return that array or null if infeasible.

### mixer [target,supplies]
Target is an exact pair [red,blue] of nonnegative quantities. Each supply [red,blue,cost,limit] gives the two nonnegative yields per scoop, price per scoop and maximum number of scoops (0 to 4). Use only whole scoops. Minimize total cost, then total scoops, then the list of scoop counts in supply order. Return that list or null if an exact blend is impossible.

### pipes [limits,edges]
Nonempty limits lists the maximum allowed number of incident pipes at each tank. Each candidate pipe [a,b,cost] links two distinct tanks in either direction. Parallel candidates allowed. Choose exactly one fewer pipe than tanks to connect all tanks while respecting the limits. Minimize total cost, then the ascending list of chosen pipe indices. Return that list or null.

### bundles [weights,count]
Split the weights in the given order into exactly count nonempty contiguous bundles. Bundle load is the sum of its weights. Minimize the largest load, then the sum of squared loads, then the ascending list of internal cut positions (number of items before each cut). Return that list or null if impossible. Zero bundles can cover only an empty list.

### stockroom [capacity,requests]
An initially empty rack holds up to capacity distinct string thread codes. Process requests in order. If a requested code is absent, fetch it and put it on the rack, first evicting exactly one resident code if the rack is full. Hits leave contents unchanged. Minimize the number of fetches, then the chronological list of evicted codes lexicographically. Return [fetch_count,evicted_codes].

### crane [stacks,target]
Two equal-size arrays of three or four strings describe stacks from bottom to top, each crate represented by one uppercase letter. There are at most five crates per configuration. Repeated letters are interchangeable. Move a single top crate to the top of a different stack with no height limit. Return the shortest list of [source_stack,destination_stack] moves transforming stacks to target, least list on ties, or null if impossible.
