# Waypoint decision plan

Before observing results, ask whether Git ancestry checks in `lanes.split_landed` cost enough to justify changing how verification decides which frozen examples to run. The unit is one corrected, locally landed t24, including the failed attempt.

## Histories and checks

Use independent offline shops with real tickets, frozen examples and local integrations. Trace ferry with 4 and 16 inherited tickets. Repeat 16 without instrumentation. Cut t24 before two further tickets land sequentially on dev. Check Git history independently against the receipts. Both verifies must run every inherited example and skip precisely the two later tickets. Restoring the baseline in z02 must fail on that inherited case. Repair only z02, require a pass, then require the merged checks to cover both later tickets as well as the inherited set and t24. Check all 24 zones and eight rider counts independently on dev, then require an unclaimed retry to be refused without changing the result. A wrong outcome invalidates a timing comparison.

Reserve rail with 12 inherited integrations for a promising alternative only. Vary the graph by opening two lanes before landing either, keeping both later merges outside t24. Freeze the candidate and prediction before running rail.

## Clocks

Sum monotonic elapsed time for t24 work from branch creation through land, including begin, draft, freeze, edits, commits, both verifies and correction. Keep history setup, other tickets, independent evidence checks, improve and refusal separate. Use the uninstrumented 16-ticket route as the delivery reference. Show traced totals alongside it to expose measurement overhead and run variation.

For each traced verify, record wall time, inclusive split time, the count and elapsed time of Git ancestry calls inside it, and time running examples and tests including base reruns. Account for merged tests under land. Keep nested spans separate. Report ancestry as a share of each verify and the full traced route, and compare its cost with test time. Use the same trace for numerator and denominator. Treat eliminating the entire split as an optimistic ceiling, never a measured saving.

## Decision

At 16 inherited tickets, investigate an ancestry alternative only if the summed ancestry calls across both verifies reach **250 ms and 10% of traced delivery time**. A smaller ceiling on savings does not justify changing this correctness check. If variation could change the decision, repeat matched histories before proceeding. These observations describe these shops only.

If warranted, compare equivalent clean deliveries with and without the change, require both thresholds in actual delivery savings and unchanged evidence, then check the frozen prediction on rail. Otherwise stop the ancestry investigation and leave rail unused. A different large cost in the trace needs its own decision and evidence.
