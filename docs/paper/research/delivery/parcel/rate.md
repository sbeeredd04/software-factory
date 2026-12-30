## Parcel rates

In services.py each function takes one list of cubic parcels in manifest order.
Each parcel is (zone, mass, side, flags), integers in 1..5, 1..60, 1..24 and
0..3 respectively. Flags 1 and 3 indicate express. Flags 2 and 3 indicate fragile.
Dimensional weight D is ceil(side cubed / 125). Billable weight W is the larger of
mass and D. Standard charge C is 10 + zone times W. Each operation is independent.

Use zero-based indices. Return tuples, including for sequences inside a result.
Preserve duplicates. Return indices in manifest order unless specified. Break ties
by earliest index or lowest zone unless specified. Empty sums, maxima and counts
are zero. Empty sequences are (). Missing indices and winning zones are -1.

1. `rate_dimensional` compares billing at W with billing at mass using the same
   formula for C. Return (total W, total extra charge, indices with D above mass).
2. `rate_girth` adds 2 per unit of length plus girth above 75. Length plus girth
   is five times side. Double that surcharge for fragile parcels. Return (total
   surcharge, largest individual surcharge, count paying it). Count zeroes if
   the maximum is zero.
3. `rate_remote` charges 13 for the first parcel to each of zones 4 and 5
   separately and 4 for subsequent parcels there. Other zones are free. Return
   (fees by parcel, total fees waived compared with 13 for every remote parcel).
4. `rate_tax` taxes combined C separately by zone at zone plus 3 percent,
   rounding each tax up. Return (taxes for zones 1 through 5 including zeros,
   total charge including tax).
5. `rate_pool` pools nonexpress parcels by zone, charging 10 per occupied
   nonexpress zone plus zone times the larger of combined mass and combined D
   there. Express parcels still cost C each. Return (total bill, savings against
   all standard charges).
6. `rate_sample` waives C for the lightest parcel by mass in each zone with
   at least three parcels. Return (waived indices, total value waived).
7. `rate_priority` assigns three premium slots, taking express parcels first,
   then others. Within each class prefer higher C then earlier index. Return
   (selected indices in priority order, total W selected). Fill as many as possible.
8. `rate_cover` insures fragile parcels for 3 per started 40 of C, capped at
   15 each. Return (total premium, indices whose uncapped premium exceeds 15).
9. `rate_lane` finds the most frequent zone among express parcels. Break ties
   by higher combined express C then lower zone. Return (winning zone, its
   express count, its express charges summed).
10. `rate_merge` considers merging one adjacent pair of the same zone. Their
    replacement charge is 10 plus zone times the larger of their summed masses
    and summed D values. Return (first index of pair saving most against their
    original charges, saving). With no eligible pair return (-1, 0).
11. `rate_pass` offers up to two flat prices of 65 per parcel. Use only where
    cheaper than C and maximize savings. Return (chosen indices in manifest
    order, total bill after substitutions).
12. `rate_points` starts at zero points. Before each parcel redeem one block
    of 8 points for a discount of 6 if possible. Then earn floor(C/25) points
    based on its standard charge. Return (redeemed indices, final points, net bill).
13. `rate_split` compares C to shipping two parcels to the same zone at half
    the side rounded up, splitting mass into floor and ceil halves. Apply
    standard pricing to both parts. Never split mass one. Return (indices where
    splitting saves money, sum of positive savings).
14. `rate_bands` groups W into 1..10, 11..25, 26..50 and above 50. Return
    (counts by band, total C by band) in increasing band order including zeros.
15. `rate_detour` starts and ends at zone zero and visits zones in manifest
    order. Each leg costs absolute zone difference times 3, plus 2 when moving
    to a higher zone. Return (total cost including return, largest leg cost,
    count of moves to higher zones).
16. `rate_pallet` bills each zone for started 80-unit blocks of combined W at
    100 per block. Return (total bill, observed zones where that beats combined
    C in ascending order).
17. `rate_labels` keeps two zone labels in a cache starting empty. Each absent
    zone costs 7 to load, evicting the least recently used zone when full.
    Each access refreshes recency. Return (load cost, evicted zones in eviction
    order, final zones from most to least recent).
18. `rate_ceiling` caps combined charges per zone at 200. In manifest order
    reduce C as needed to stay within each cap. Return (actual charges in
    order, number of partially charged parcels, number charged zero). Partial
    charges are positive and strictly below C.
19. `rate_padding` increases fragile parcel sides by two before computing D
    and C, even above 24. Return (total extra charge, count of parcels with
    increased W, maximum W increase).
20. `rate_density` classifies parcels as dense if mass exceeds twice D and
    light if D exceeds twice mass. Return (dense indices, light indices,
    combined C for all remaining parcels).
21. `rate_claims` refunds half C rounded down for fragile parcels, capped
    at 90 total for the manifest. Process in descending C then index ascending,
    allowing partial refunds. Return (refunds in original order including zeros,
    unused refund budget).
22. `rate_locker` offers one locker of each side 8, 12, 16 and 20. In manifest
    order place each parcel in the smallest remaining locker that fits its side.
    Return (assigned locker sides in order using zero for failures, total C
    of unplaced parcels).
23. `rate_bundle` finds the longest contiguous sequence with total C at most
    300. Return (start index, length, total C there). Require at least one
    parcel or return (-1, 0, 0).
24. `rate_divisor` recomputes prices using 200 instead of 125 as dimensional
    divisor. Return (total savings, zone with highest combined savings among
    observed zones, savings for that zone). Include zero savings.
25. `rate_fuel` adds 12 percent of C for express parcels and 7 percent for
    others. Carry fractional amounts forward across parcels. Charge only whole
    units as they accumulate. Return (fuel charges by parcel, final leftover
    hundredths).
26. `rate_span` measures the last index minus first index for each observed
    zone. Return (zone with widest span, width, number of parcels for other
    zones strictly inside that span).
27. `rate_minimum` raises each observed zone's combined C to at least 100,
    assigning the extra to its last parcel. Return (adjusted prices in order,
    sum of increases).
28. `rate_dispatch` starts a new trip before any parcel whose zone is lower
    than the preceding zone or whose express status differs from it. Return
    (total W per trip in order, sum of trip fees of 8 plus highest zone per trip).
29. `rate_steps` charges 16 for the first 5 units of W or less, then 4 per
    started group of 3 further units up to W of 20 and 2 per additional unit
    above 20. Return (total alternative charge, indices where C is strictly
    cheaper, count of equal prices).
30. `rate_center` chooses an integer hub zone from 1 through 5 minimizing
    the sum of W times absolute zone distance from the hub. Return (chosen zone,
    minimized sum, count of minimizing zones). For no parcels return (-1, 0, 0).
