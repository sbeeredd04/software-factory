## Print room costs

In services.py each function takes one list of print jobs in arrival order. A job
is (stock, pages, copies, ink), integers in 1..5, 1..20, 1..9, 0..3 respectively.
Its volume V is pages times copies. Its base price B is V times (stock + ink).
All indices start at zero. Return tuples, including for sequences within a result.
Use zero for empty totals, counts and maxima, () for empty sequences and -1 for
missing indices or winners. Keep duplicates. Break ties by earliest index or lowest
stock number unless specified. Each operation stands alone.

1. `rate_duplex` uses ceil(pages/2) sheets per copy. Return (total sheets, total
   blank sides, sum of each job's sheets times its stock).
2. `rate_plates` charges 9 per distinct (stock, ink) combination plus 2 per
   subsequent job using a previously seen combination. Return (setup cost,
   indices charged 9 in arrival order).
3. `rate_progressive` prices each job's first 12 impressions at 5 each, next 28
   at 3 each and remainder at 1 each. Use V as impressions. Return (total cost,
   number of jobs reaching the third band, largest single job cost).
4. `rate_coupons` gives a shared credit of 70 against base prices in arrival
   order. Apply as much credit as possible to each. Return (remaining credit,
   tuple of amounts payable per job).
5. `rate_rebate` totals B separately by stock. Stocks with total at least 120
   receive floor(total/8) back. Return (combined refund, sorted eligible stocks).
6. `rate_switch` charges 4 per stock change and twice the absolute ink difference
   between successive jobs. Return (sum of transition costs, destination index
   of most expensive transition, its cost). Include zero-cost transitions.
7. `rate_gallery` selects three consecutive jobs with largest sum B. Return
   (start index, sum, distinct ink count in selection). Require all three.
8. `rate_proofs` prints one copy free per job with ink above zero. Return
   (total base price after removing those copies, free pages by ink level as
   four totals ordered 0 through 3). Include zero totals.
9. `rate_median` finds the lower median of base prices, using the lower middle
   element for even lengths. Return (median, count strictly above, sum of absolute
   deviations from median). Empty median is zero.
10. `rate_booklets` pads each copy to the next multiple of four pages, leaving
    exact multiples unchanged. Return (added page count, number of affected
    copies, indices with at least ten added pages across their copies in input order).
11. `rate_batches` groups consecutive jobs of identical stock into maximal runs.
    Return (tuple of total V per run in order, combined fees of 6 per run plus
    1 per started 25 impressions in that run).
12. `rate_break_even` compares paying B with paying 22 + 2V per job. Choose
    the cheaper method independently. Return (total chosen price, indices choosing
    the second method strictly in input order, tie count). Use B for ties.
13. `rate_trays` assigns each job to whichever of two trays has lower accumulated
    V, preferring tray zero on ties. Return (final volume on tray zero, final
    volume on tray one, tray numbers in assignment order).
14. `rate_loss` wastes one sheet per started 15 impressions of each job plus one
    additional sheet per job with ink 3. Return (total waste, sum of waste times
    stock, maximum waste on any job).
15. `rate_discount` discounts every third job in arrival order within each stock
    by floor(B/4). Return (discounted job indices in input order, total discount).
16. `rate_catalog` ranks observed stocks by decreasing combined V, then increasing
    stock number. Return (ranked stock numbers, combined V of top two stocks or
    all available if fewer).
17. `rate_budget` buys the longest prefix costing at most 250 in base prices.
    Return (jobs bought, unspent budget, first excluded index).
18. `rate_overrun` compares each job's V to the previous job's V. Return
    (sum of positive increases, indices with V at least double the previous V
    in input order). Ignore the first job.
19. `rate_quotes` ranks jobs by increasing unit price B/V, then decreasing V,
    then index. Return (first four available indices in rank order, sum B for
    those jobs).
20. `rate_repeat` treats exact duplicate jobs beyond the first occurrence as
    reprints costing only V. Return (total price including first occurrences at
    B, reprint count, total savings).
21. `rate_rush` adds ceil(B/5) to jobs of at most two copies and at most
    eight pages. Return (surcharges per job in arrival order including zeros,
    total price including surcharges).
22. `rate_cartons` packs whole jobs in order into one open carton of capacity
    90 impressions. Start another if the next job would overflow. Jobs over 90
    occupy a carton alone. Return (carton loads in order, total unused capacity
    counting oversized cartons as zero unused).
23. `rate_signature` pools V by stock and buys bundles of 32 impressions per
    stock. Return (total bundles needed, unused impressions per stock ordered
    1 to 5 including zeros).
24. `rate_peak` finds the longest contiguous stretch of jobs with ink at
    least 2. Return (start index, length, sum B in stretch).
25. `rate_commission` charges 7 percent of B rounded to nearest integer with
    halves up on each job. Return (sum of charges, charge computed once on
    combined B by same rule, signed difference of first minus second).
26. `rate_pairing` pairs successive occurrences of each stock, first with second,
    third with fourth and so on. Save the smaller B in each pair. Return
    (total savings, sorted unpaired indices).
27. `rate_capacity` runs jobs sequentially, each taking ceil(V/6) minutes.
    Return (total minutes, index of first job finishing strictly after minute
    30, minutes beyond 30 floored at zero).
28. `rate_balance` divides jobs at a cut between jobs into two nonempty groups
    preserving order. Minimize absolute difference in combined B. Return (earliest
    right group start index achieving minimum, minimum difference). Return (-1, 0)
    if no cut exists.
29. `rate_reserve` allocates 60 impressions of stock per stock number. Deduct
    V in input order only when fully covered. Return (rejected indices in order,
    total impressions accepted, remaining reserve summed over all five stocks).
30. `rate_threshold` for each observed ink level finds the first job where
    cumulative B for that ink reaches 100. Return (crossing indices sorted
    ascending, sum of final B totals for levels that never reach 100).
