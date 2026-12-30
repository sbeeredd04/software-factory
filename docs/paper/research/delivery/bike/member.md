## Memberships

Define these functions in `services.py`. Each takes one list of tuples. Process in order unless stated. Tags and IDs are strings. Days are nonnegative integers in nondecreasing order. Amounts and counts are positive integers unless stated. Start empty. Return tuples throughout, including collections of rows. Sort rows lexicographically unless stated. Event indices start at zero. Rejections do not change state, but time still advances. Empty collections and totals are () and 0.

### `member_terms`

(day,rider,op), op buy, freeze or resume. A buy adds 30 days to the later of day or exclusive end, unless frozen. Freeze an active term by saving days left. Resume only a frozen term with end day plus days left. Reject other invalid moves. Return (rows,rejected_indices), rows (rider,status,value) for every buyer. Use frozen with days left or active/expired with end, judged on final day.

### `member_households`

(op,adult,child), op link or cut. Link puts a root child and its subtree under adult. Reject cycles and merged households over four people. Cut removes only an existing direct link. All mentioned IDs count even on failure. Return (rows,rejected_indices) with (person,root,depth) for everyone. Roots have depth zero.

### `member_credits`

(day,rider,op,n), op gift, earn or spend. Gift and earn create n credits expiring at start of day+5 and day+12 respectively. Spend in earliest expiry then issue order. Reject insufficient spends in full. Return (live,expired,rejected_indices) with live (issue_index,remaining) after final event and expired the total unused credits lost.

### `member_referrals`

(op,a,b), op invite or ride. Invite makes a the permanent sponsor of b. Reject cycles, second sponsors and invites to anyone who has ridden. Ride counts one trip for a (ignore b). On trip three only, award 5 points to the sponsor and 2 to that sponsor's current sponsor if present. Return (positive_points,rejected_indices) with (rider,total) rows.

### `member_passes`

(day,rider,fare). For each rider buy only on the first uncovered trip day, repeating until all trips are covered. Pay the entire day's fares or buy an unlimited 3-day pass for 9 or 7-day pass for 16, including purchase day. Minimize total cost, then purchase count, then chronological tuple of (day,duration), using 1 for daily fares. Return rows (rider,cost,purchases).

### `member_discounts`

(rider,cart,group,op,n), one coupon per index. Cart amount consistent per rider. Choose zero to two coupons per rider, all different groups. Apply in index order. Op off subtracts n, pct subtracts floor(current*n/100), n<=100 for pct. Clamp at zero after each step. Minimize final amount, then coupon count, then tuple of indices. Return rows (rider,amount,indices).

### `member_fares`

(day,rider,fare). Cap each rider's charges at 10 per day and 28 per week (day//7). Only actual charges count toward either limit. Charge up to both limits. For each ride attribute the reduction from the daily limit first, then any extra reduction from the weekly limit. Return (charges,rows), charges in input order, rows (rider,total_paid,daily_savings,weekly_savings).

### `member_refunds`

(op,id,n), op sale or return. Sale opens a unique order for n with a fee of ceil(n/10) included. Reject reused IDs. Return reverses n gross on an existing order up to its remaining gross, rejecting excess. Total cash refunded so far must equal floor(cumulative_returned * original_net / original_gross), net excludes fee. Return (payments,rows,rejected_indices), payments (index,cash_increment) per accepted return and rows (id,gross_left) for all sales.

### `member_claims`

(op,id,n), op file, urgent, cancel or fund. File or urgent opens a claim of n under a never-used ID. Cancel removes a pending claim. Fund adds n to the pool (ignore id). Reject invalid actions. After each event fully pay as many claims as possible, choosing among affordable claims urgent first then earliest filed. Return (balance,paid,pending,rejected_indices) with paid IDs in payout order and pending IDs sorted.

### `member_tiers`

(day,rider,points). After adding points, rank this rider on points in days day-29 through day. Tiers 0,1,2 start at 0,10,25. Record changes from previous observed tier (initially 0), including drops. Return (changes,rows) with (index,new_tier) changes and (rider,last_observed_tier,highest_observed_tier) rows.

### `member_streaks`

(day,rider). A streak spans ridden days with at most one missing calendar day in the whole span. Ignore duplicates. For each rider choose longest span including gap, then earliest start. Return rows (rider,start,end,missing_day) using inclusive ridden endpoints and -1 for no gap.

### `member_seats`

(op,rider,plan), op join or leave. Each plan has two seats and a FIFO queue. Join puts a rider in the first free seat or queues them. Reject anyone already enrolled or queued anywhere. Leave removes a seated or queued rider from the named plan only, promoting if needed. Reject invalid leaves. Return (rows,promotions,rejected_indices) with (plan,sorted_seated_ids,queue_ids) for nonempty plans and promotions (event_index,rider).

### `member_wallets`

(op,id,n) for one wallet. Load credits n (tag load, ignore id). Hold reserves n available funds under an ID without an open hold (tag hold). Capture closes that hold charging n and releasing excess, only if n fits the hold (tag capture). Void releases a hold (tag void, ignore n). Reject missing holds or invalid moves. Allow ID reuse after closure. Return (available,total_charged,open_holds,rejected_indices), holds (id,n).

### `member_copay`

(group,rider,weight,bill), bill constant per group. Sum weights per group and rider. Split each group's bill proportionally by weight in whole units. Floor each share then give one unit each in descending fractional remainder order, breaking ties by smaller rider ID, until exhausted. Return (shares,totals) with (group,rider,amount) including zeros and (rider,total_across_groups).

### `member_miles`

(rider,budget,cost,value), one reward per index. Budget constant per rider. Choose a subset per rider within budget maximizing total value, then minimizing cost, then minimizing ascending tuple of indices lexicographically. Return rows (rider,value,cost,indices) even if none fit.

### `member_invoices`

(op,rider,n,due), op bill or pay. Bill creates an invoice for n due on integer due. Pay adds n to rider credit (ignore due). After each event apply that rider's credit to open invoices by smallest due then earliest index, allowing partial payments. Return (open,credits,applications) with (bill_index,balance), (rider,positive_credit) and (event_index,bill_index,amount) in actual application order.

### `member_invites`

(day,host,guest). Accept a guest ride only for distinct IDs, at most two accepted rides per host in days day-6 through day, and at least ten days since the guest last rode as guest with any host. Roles count independently. Return (accepted_indices,rejections,totals) with (index,reason) using first applicable of self, limit, recent and (host,count) for successful hosts.

### `member_badges`

(rider,mode), mode road, hill or park. Award a badge each time a rider's last four modes are road hill road hill or hill park park road. Allow overlapping matches. Return (awards,progress) with (index,pattern_number) using 1 and 2 respectively, and (rider,length) of longest final suffix matching a proper prefix of either pattern, including zero.

### `member_strikes`

(day,rider,op), op fault, appeal or ride. Fault adds a strike. Appeal removes the most recent live strike or fails if none. Strikes expire at day+14. Upon three live strikes clear them and suspend through day+6 inclusive. During suspension reject every event. Otherwise rides succeed. Return (suspensions,rejected_indices,rows) with (index,rider) triggering suspensions and (rider,live_count,remaining_suspension_days) on final day including that day for every ID.

### `member_matching`

(start,end,rider), one availability window per distinct rider, valid integer days start < end, arbitrary order. Pair riders for a lesson if windows overlap for at least one day (end exclusive). Repeatedly take unprocessed rider with earliest end, breaking ties by ID. Pair with first compatible remaining rider in same ordering or mark solo. Return (pairs,solo_ids), pairs (first_id,second_id,later_start) in selection order, solos sorted.

### `member_proration`

(day,rider,rate), rate nonnegative. Rate starts at zero. Set monthly plan rate from this day until next change, last change on same day wins. Months are blocks of 30 days starting at 0. Bill through end of last event's month for all riders. For each rider-month sum daily rates then divide by 30 rounding up once. Return (bills,totals) with positive (month_index,rider,charge) and (rider,total) for all IDs.

### `member_bonus`

(day,rider,employer,n). Match contributions n at half rate (floor) for each rider and employer within a month (day//30), carrying odd units. Limit cumulative match to 8 per rider across employers and 15 per employer across riders each month. Credit only the incremental match as earned, forfeiting excess. Return (matches,totals) in input order for matches and sorted (employer,total) across months including zeros.
