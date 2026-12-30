## Dispatch analytics

Operations in this section share inputs but have separate outputs. Each takes a
list of (source, destination, cost) in input order. Endpoints are distinct nonempty
strings. The last cost for a directed arc wins. Zero deletes that arc. Other costs
are positive integers. Keep every observed vertex, even isolated ones. Use the
final network except where stated. Paths follow arrows. All sequences, including
nested sequences, are tuples sorted by Python order unless another order is
specified. Empty sequences are (). Count paths only between distinct endpoints.
Shortest means minimum total cost. For any path with tied cost choose the
lexicographically smallest vertex sequence. Never repeat a vertex in a path.

### `dispatch_distances`
Return (tuple of (source,destination,distance) for reachable ordered pairs,
number of unreachable ordered pairs, (source,destination,distance) with largest
finite shortest distance or () if none, ties by smallest endpoint pair).

### `dispatch_itineraries`
For each reachable ordered pair return (source,destination,chosen shortest
path as vertex tuple in traversal order,number of different shortest paths).

### `dispatch_coupon`
For each reachable ordered pair make exactly one traversed arc free. Return
(source,destination,best discounted cost,original shortest distance minus
discounted cost) rows.

### `dispatch_trucks`
For every reachable ordered pair minimize the most expensive single arc.
Among paths attaining that minimum minimize hops. Return rows of
(source,destination,minimum peak arc cost,minimized hop count).

### `dispatch_zones`
Group mutually reachable vertices. Return (tuple of groups as sorted vertex
tuples, tuple of distinct (from group minimum,to group minimum) arcs between
groups, tuple of group minima with no outgoing cross-group arc).

### `dispatch_failures`
Remove each vertex independently. Return (vertex,number of previously reachable
ordered pairs between surviving vertices that lost connectivity,number that
remain reachable but with increased shortest distance) rows, descending lost,
then descending increased, then vertex ascending.

### `dispatch_critical`
For each directed arc remove it alone. Return (source,destination,number of
ordered pairs losing reachability, sum of increases in shortest cost across
pairs still reachable) rows, only where at least one of the numbers is positive.

### `dispatch_hubs`
For each vertex use shortest round trips to all other mutually reachable
vertices. Sum the two independently shortest directed paths, which may share
vertices. Return (vertex,number of other such vertices,total round-trip cost,
maximum round-trip cost or 0) rows, ordered by descending number then ascending
total then vertex ascending.

### `dispatch_circuits`
For every vertex return (vertex,lowest-cost nonempty cycle through vertex or 0,
chosen cycle as a vertex tuple including its start again at the end or ()).
Only this closing repeat is allowed. Break cost ties by smallest cycle tuple.

### `dispatch_forest`
Ignore directions, using the cheaper available direction per undirected pair.
Scan undirected edges ordered by cost then smaller then larger endpoint and
select those connecting currently separate components. Return (tuple of selected
(smaller,larger,cost) rows in selection order,total cost,tuple of final components
as sorted vertex tuples).

### `dispatch_levels`
Repeatedly take all vertices without incoming arcs from remaining vertices
and remove them together until stuck or done. Return (tuple of sorted layers
in removal order,tuple of remaining vertices,tuple of remaining vertices that
lie on a directed cycle).

### `dispatch_detours`
For every directed arc with an alternative path between its endpoints after
deletion, return (source,destination,alternative shortest distance minus
original direct arc cost,chosen alternative path as traversal-order tuple).

### `dispatch_changes`
After each input event compare reachability and shortest distances with those
just before it. Return (zero-based event position,newly reachable pair count,
newly unreachable pair count,strictly cheaper pair count,strictly costlier
pair count) rows for events with at least one change. Price comparisons
require reachability in both snapshots. All vertices exist from the start.

### `dispatch_reuse`
For each directed arc count the ordered pairs whose chosen shortest path uses it.
Return (source,destination,count,tuple of those (start,end) pairs) rows for
positive counts only, ordered by descending count then ascending endpoints.

### `dispatch_exchange`
Find all directed three-edge cycles. Represent each by its three vertices in
traversal order starting at the smallest, without the repeated last vertex.
Reverse directions are separate. Return (tuple of (cycle tuple,total cost) rows,
tuple of (vertex,number of cycles containing vertex) rows for all vertices).

### `dispatch_coverage`
Each depot covers itself and vertices reachable at total cost at most 5.
Repeatedly choose an unused vertex covering most as-yet-uncovered vertices,
breaking ties by smallest vertex, until every vertex is covered. Return a tuple
of (chosen vertex,tuple of newly covered vertices) in choice order.
