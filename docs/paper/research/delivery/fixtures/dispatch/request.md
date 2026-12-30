# One release for the dispatch desk

Add the following independent capabilities to Depot in app.py. Keep the existing API and behavior.
Each change must work on the same depot. Reads never mutate it. Errors leave it unchanged.
Reject unknown parcel keys with KeyError and cancelled parcels, unknown vans,
nonpositive weights or capacity violations with ValueError.

1. reweigh(key, weight) replaces a parcel's weight at its original unit price.
   Count its existing weight as available space. Return the new fee.
2. report() returns all vans as a list of (van, active_count, free_weight, fees) tuples,
   ordered by descending fraction of capacity used, then van name ascending.
   Include empty vans. Sum booked fees. Order fractions exactly even for large integers.
3. choose(weight, exclude=()) returns the cheapest van with space outside the excluded
   van names. Break unit price ties by least leftover space after loading, then by
   van name ascending. Return None if nothing fits. Validate all exclusions.
4. combine(keep, retire) merges distinct active parcels on the same van with the same
   booked unit price. Otherwise raise ValueError. Add both weights under keep and cancel
   retire permanently. Return the resulting fee. Keep capacity usage unchanged.
5. load_many(rows) takes a list of (key, van, weight) tuples and applies the same rules
   as load, including between rows. Return the sum of new fees. Reject the whole list
   on any error, with no keys consumed.
6. unload_plan(van, target) returns a list of active keys to remove to get at least
   target free weight on van. Choose the heaviest parcels first, breaking ties by key
   ascending. Stop once sufficient. Return [] if already enough. Accept target zero,
   reject negative or above-capacity targets with ValueError. Do not unload anything.
7. swap(first, second) exchanges two active parcels between different vans using each
   destination's current unit price. Check available space after both unloads. Reject
   the same van with ValueError. Return the new fees as a tuple in argument order.
