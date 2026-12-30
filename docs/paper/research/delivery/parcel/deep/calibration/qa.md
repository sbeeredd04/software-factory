## Proof inspection schedules

Each independent function in `services.py` takes one list of up to seven
(ink, release, duration, due) integer tuples. Inks are 0 through 3, releases
0 through 7, durations 1 through 5 and due dates 1 through 9 ticks after
release. Use zero-based indices and integer ticks from zero. Start empty
with one desk unless specified. Work runs uninterrupted from start inclusive
to finish exclusive unless stated. Finish at due is on time. Start as early
as possible (ASAP), waiting for releases if needed. Resolve remaining ties by
lowest input index or lexicographically smallest index or label tuple.
Process simultaneous releases by index. Return tuples at every level.
Empty counts, waits and overall finish default to zero.

1. `qa_interrupt` Each tick run one unit of the released unfinished job with least remaining work, then earliest due date. Return (run indices per busy tick, completion order, total positive tardiness).

2. `qa_slice` Serve a FIFO queue for two units per turn or until done. Admit releases during and at the end of each turn before requeuing the unfinished job. Return (turns as (index,start,length), finish times in input order).

3. `qa_mount` Dispatch in input order to two desks. After release and desk availability, mounting costs two ticks if changing a nonempty desk's ink. Choose earliest finish then lower desk number. Return ((desk,start of mounting,finish) per job, total mounting time).

4. `qa_bundle` At each free instant take the earliest due ready job and up to two more ready jobs of its ink by due date. Inspect together for maximum duration. Return (batches as (indices in selection order,finish), sorted tardy job indices).

5. `qa_expire` When free, discard all ready jobs that can no longer finish on time in index order, then start the longest surviving ready job. Return (service order, discard order, idle ticks before last decision including initial idle).

6. `qa_cool` An ink must rest three ticks after each finish. Always take the earliest feasible start, then least slack (due minus finish). Return (schedule of (index,start), ticks idle solely for cooling while released work waits).

7. `qa_blackout` Process in input order. Desk closes for ticks 4 and 5 in every seven starting at tick zero. Jobs may pause only for closure. Return (actual first working ticks, finish times, indices interrupted after starting).

8. `qa_retake` In release order use a single desk. Each late first inspection generates one extra inspection of half duration rounded up released two ticks after finishing. Merge retries by release, preferring originals on ties. Return (all visits as (index,finish), retry indices in service order).

9. `qa_tandem` In input order each job uses a scanner for its duration then a lamp for its ink number plus one ticks. The scanner stays blocked until the lamp accepts the job. Return ((scan start,lamp start,lamp finish) per job, total blocked ticks).

10. `qa_age` When free choose a ready job minimizing due date minus twice the number of full three-tick periods waited since release, then shortest duration. Return (service order, effective dates at dispatch, maximum wait).

11. `qa_reserve` Choose fixed intervals starting at release with no overlap and no repeated ink. Maximize total duration then count. Return (total duration, chosen indices ascending).

12. `qa_pack` Choose an input subsequence runnable by all its deadlines, starting each as early as possible. Maximize count then minimize final finish. Return (chosen indices, final finish, number tied before index tie break).

13. `qa_order` Permute all jobs starting each as soon as possible. Minimize total positive tardiness then number of ink switches then finish. Return (order, total positive tardiness, switches, finish).

14. `qa_balance` Assign all jobs to desks 0 or 1, preserving input order per desk. Start each ASAP. Minimize latest finish then difference of desk finishes. Return (desk per job, finishes by desk, count of optimal assignments before index tie break).

15. `qa_witness` Pick minimum integer ticks hitting each inclusive release-to-due window at least once. Return (lexicographically first tick tuple, count of minimum solutions, ticks common to all sorted).

16. `qa_chain` Find longest input subsequence of strictly increasing due dates with neighboring inks different and neighboring fixed jobs separated (earlier release plus duration at most next release). Return (indices, sum of durations, number of longest chains).

17. `qa_split` Cut input into consecutive nonempty batches of at most three distinct-ink jobs with no ink repeated within a batch. Start a batch once all released and previous done. Duration is maximum in batch. Minimize finish then batch count. Return (exclusive batch end indices, finish).

18. `qa_pair` Form disjoint pairs with different inks and a common feasible start for their parallel inspection (both finish on time). Maximize pairs then minimize sum of absolute duration differences. Return (sorted increasing index pairs, difference sum, unpaired indices ascending).

19. `qa_cover` Select jobs whose fixed release-start intervals jointly cover every busy tick of the full set. Minimize total duration then job count. Return (ascending indices, redundant work ticks counting multiplicity).

20. `qa_route` Visit every observed ink once in any order, beginning at ink zero. Travel costs absolute ink difference before each visit. Run its jobs in input order ASAP. Minimize late count then finish. Return (ink order, late indices in service order, finish).

21. `qa_pressure` Consider every window from some release to some strictly later due date. Count only jobs released and due inside (both bounds inclusive). Return (maximum total duration minus window length, sorted (start,end) attaining it, indices included in all winners ascending). Empty returns (0,(),()).

22. `qa_insert` Insert each incoming job into the current sequence at the position minimizing total positive tardiness on ASAP replay, then finish, then earliest insertion position. Return (insertion positions, final order, final total tardiness).

23. `qa_backfill` In input order place each job as late as possible between release and due without overlap. Reject if impossible. Return (sorted (start,index) reservations, rejected indices in order, count of distinct occupied runs of consecutive ticks).

24. `qa_clash` Link jobs of different inks with overlapping fixed release-start intervals. Return (connected components as sorted index tuples in smallest-index order including isolates, all indices of maximum degree ascending, edge count).

25. `qa_trim` Scan in due order, ignoring releases. Append each job and if cumulative retained duration exceeds this due date eject one longest retained job (highest index on ties). Return (ejection order, retained order, retained completion times from zero).

26. `qa_spill` At release admit each job to a waiting room of capacity three, ejecting latest due then highest index on overflow. After all admissions each tick, if free serve earliest due. Return (ejection order, service order, finish).

27. `qa_repair` Delete exactly one job. Replay the rest ASAP in input order. Minimize number late then total positive tardiness. Return (all optimal deleted indices ascending, late count, total tardiness). Empty gives ((),0,0).

28. `qa_relay` Reserve fixed release-start jobs by release. Reuse an idle desk with matching last ink if possible, otherwise any idle desk. Within each preference choose most recent finish. Open the next desk if needed. Return (desk numbers in input order, ink changes, last finishes by desk).

29. `qa_drift` Find a longest consecutive input block feasible ASAP by all due dates even with one tick setup after release on each ink change. Prefer least idle time between jobs excluding setup then earliest start. Return (indices, finishes, idle). Empty or impossible gives ((),(),0).

30. `qa_share` Every tick cycle through inks starting at zero, skipping those without ready unfinished work. Run one tick of earliest due work for the chosen ink. Resume search at next ink, retaining position through idle ticks. Return (job indices in busy tick order, finishes in input order, total waits including pauses).
