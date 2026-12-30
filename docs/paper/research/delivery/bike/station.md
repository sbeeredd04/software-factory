## Station operations

Each function takes one list of tuples. Process in input order unless specified. Commands below give
the literal string tag followed by its fields, so take bike denotes ("take",bike). IDs and types are strings. Times are integer minutes,
nondecreasing in timed command streams. Quantities are positive integers, counts and charge levels
can be zero. State starts empty, totals at zero. Reject commands failing their stated requirements without applying them.
"New" or "absent" means absent from current state. Released IDs can be reused.
Indices start at zero. A single result sequence of scalar values is a flat tuple. Return tuples at every level. "Rows" means sorted tuples in Python order,
"log" preserves action order, "bad" lists rejected event indices in order. Break remaining ties
by smallest ID. Empty inputs follow the same rules.

### `station_docks`

Circular rack starts with zero slots. size n resizes to slots 0 through n-1, rejecting loss of
occupied or blocked slots. toggle i flips a valid unoccupied slot's block. park bike i requires
absent bike and valid i. Search clockwise from i, wrapping, for the first free unblocked slot.
Reject if none. take bike requires and removes a parked bike. Return (rows of (slot,bike), sorted blocked
indices, total steps from preferred slots for successful parks, bad).

### `station_returns`

dock d type installs a new empty dock. back bike type parks an absent bike in a vacant exact
match, falling back to a vacant "any" dock. Within a tier prefer fewest prior successful parks.
Reject if none. go bike frees its dock, requiring a parked bike. Return (log of (bike,dock)
placements, rows of (dock,bike) still parked, bad).

### `station_holds`

Before each command, even a rejected one, release holds whose deadline is at or before t. stock t bike adds a bike absent from both holds and free stock. hold t user duration reserves the smallest free bike until t+duration. Require no current
hold for this user and a free bike. cancel t user releases a current hold. claim t user removes
a currently held bike and ends its hold. Return (sorted free bikes, rows of (user,bike,deadline)
active, log of (user,bike) claims, bad).

### `station_transfer`

open s capacity count adds a new station with count <= capacity. send id a b n moves n available
bikes from a into transit and reserves n spaces at b. Require distinct known stations, unused
shipment ID among active shipments and enough unreserved space. land id delivers an active shipment. undo id
returns it to origin if enough unreserved space there. Both end it on success. Return (rows
of (station,onHand,reserved), active rows (id,a,b,n), total bikes landed, bad).

### `station_repair`

flag bike fault severity sets or replaces a positive severity. clear bike fault removes an
existing fault. next (tag alone) repairs one fault. Choose bike with greatest summed severity
then smallest bike ID. Remove its highest severity fault, tie by smallest fault ID. Reject if
none. Return (repair log of (bike,fault,severity) for next only, remaining rows of
(bike,fault,severity), bad).

### `station_balance`

Each (station,count,target) gives a unique station's stock and desired count. Repeatedly move
as many bikes as possible without crossing either target from the greatest surplus to the
greatest deficit. Stop once either side runs out. Return (log of (source,destination,quantity),
rows of (station,finalCount) for all stations, total remaining deficit).

### `station_queue`

join group n appends a new waiting group needing n bikes. drop group removes an existing
waiting group. add n adds bikes. After each command, serve whole groups in FIFO order until
the first cannot fit, consuming bikes. Served or dropped IDs can join again. Return
(log of (eventIndex,group) served, waiting (group,n) pairs in queue order, bikes left, bad).

### `station_pressure`

Each (time,count,capacity) sample describes a station until the next sample. Times strictly
increase, capacity positive, 0 <= count <= capacity. Last sample contributes no time. Merge
consecutive empty periods and consecutive full periods separately, even across capacity changes.
Return (empty minutes, full minutes, longest empty span, longest full span). Each span is
(start,end) with earliest start winning ties, or () if absent.

### `station_outages`

Each (station,start,end) closes that station on [start,end), start < end, in arbitrary order.
Merge overlapping or touching closures per station. Return (merged rows of (station,start,end),
total station-minutes lost, maximum simultaneous distinct closed stations, earliest time
at that maximum or None for no closures).

### `station_access`

link a b opens a one-way path, shut a b closes it. Repeating either is harmless. route a b
queries the shortest current path by edge count, ties by lexicographically smallest full
path. Any station can reach itself. Return (log of path tuples including both ends or () when
unreachable, total edges on returned paths, rows of remaining directed edges (a,b)).

### `station_pools`

stock s count sets a station's inventory. pair a b toggles an undirected link between distinct
stations. ask s inspects the stations reachable from s including itself. Every mention creates
missing stations at zero. A pair always contains two distinct IDs. Return (query log of (s,numberReachable,totalReachableBikes),
rows of (sorted member IDs,totalBikes) for final connected components).

### `station_charge`

plug bike n appends an absent bike needing n units. pull bike requires and removes a queued bike.
power n spends up to n units one at a time on the head, moving it to the tail after each unit
unless finished, then removing it. Unusable power is lost. Return (completion log of
(eventIndex,bike), queue of (bike,unitsLeft) head first, wasted units, bad).

### `station_batteries`

store id level puts an absent battery on the shelf. swap id level minimum brings an absent
battery for exchange. Give out the lowest shelf level strictly above level and at least
minimum, then shelve the incoming battery. Reject if none qualifies. Return (rows of
(id,level) on shelf, log of (incomingID,outgoingID), total level gain over exchanges, bad).

### `station_divert`

site s x y slots sets or replaces coordinates and available return spaces. back x y radius
uses one space at the nearest site with space within radius inclusive, by Manhattan distance.
Reject if none. Coordinates are integers, slots and radius may be zero. Return
(log of (eventIndex,site) assignments, total distance, rows of (site,remainingSpaces), bad).

### `station_capacity`

Each (station,delta) changes inventory by a signed integer. For each station choose the smallest
nonnegative initial stock that keeps all counts nonnegative, then smallest rack capacity covering
all counts including initial. Return (rows of (station,initial,capacity,finalCount,firstPeak),
sum of initial stocks, sum of capacities). firstPeak is the first global event index attaining
capacity for that site or -1 if initially at capacity.

### `station_audit`

Each (time,bikes) is a complete scan with a tuple of distinct bike IDs, times strictly increasing.
Track a bike from first sight. One missed scan marks it suspect, a second consecutive miss
marks it lost once. A sighting resets misses and records recovery only if lost. Return
(log of (time,bike,"lost" or "found") sorted by bike within each scan, sorted suspect IDs,
sorted currently lost IDs).

### `station_pairs`

Each (time,origin,destination) is a trip between distinct sites in nondecreasing time. Pair
each arriving trip with the oldest still unpaired reverse trip at most 30 minutes earlier,
including simultaneous trips, ties by input index. Return (log of (olderIndex,newerIndex),
all unpaired indices in ascending order including expired trips, sum of paired time gaps).

### `station_clearance`

Five service positions are available at every minute. book id start end n reserves n on
[start,end), start < end. Reject duplicate active IDs or exceeding five anywhere. cancel id
removes an active booking. Commands can concern any time in any order. Return (sorted active
IDs, maximum simultaneous final demand, first minute at that maximum or None if empty, bad).

### `station_towing`

park t bike adds an absent bike. touch t bike resets the age of a present bike. pass t age n
tows up to n bikes whose age since parking or touch is at least age, oldest first then bike ID.
Age threshold may be zero. Return (tow log of (t,bike), remaining rows (bike,lastTime),
sum of ages at tow, bad).

### `station_beacons`

Each (time,dock,occupied) reads a dock sensor, occupied is 0 or 1. Times strictly increase.
Each dock starts at confirmed 0. Change its confirmed value only after three consecutive
readings of that dock disagree with it, ignoring other docks. Return (log of
(time,dock,newValue) on confirmation, rows of (dock,confirmed,pendingDisagreementCount)
for every seen dock).

### `station_vans`

van id capacity registers a new empty van. load site n assigns one indivisible batch to
the van with least free room that can fit it, rejecting if none. visit id site unloads
all batches for site on that van, requiring at least one. Return (log of (site,n,van)
loads, total unloaded bikes, rows of (van,freeRoom,rows of (site,totalOnboard) for
nonzero loads) including empty vans, bad).

### `station_lanes`

Each (start,end) requests one maintenance lane during [start,end), start < end. In order of
start then input index, use the smallest available lane number starting at zero, adding a lane
only when all are busy. Return (assigned lane numbers in original input order, rows of
(lane,jobCount,busyMinutes), sum of idle minutes between successive jobs on each lane).
