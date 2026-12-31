# When a recovered ticket hides the right comparison

A library checks both expiry notices and renewal reminders under the label `notifications`. An earlier digest failure later passed. Comparing expiry with digest leaves no passing ticket that exercised both. A different ticket failed on renewal, and one successful run checked expiry and renewal together. The original brief stopped at digest. The revised brief shows the developer the renewal failure and the joint passing run.

## Selection rule

The unit is one repeated check on a named ticket. Assume the recorded histories have already been classified. Take a failed focus, another failed ticket and a distinct ticket that only passed the check. At least one displayed failure must still be open for a handoff lead. A retest with unknown results counts as open. One passing ticket must cover every command that failed on either example. A missing command can match by label only when all three records use that convention. Reject malformed signatures and mixtures of named and unnamed commands.

The old selector chose a contrasting outcome before asking whether a joint pass existed. Keep that pair if it works. Otherwise consider comparable pairs in the original priority order. With an open focus, try recoveries before repeated failures and unknown outcomes. With a recovered focus, retain an open example. Within a group use ticket ID. For the chosen pair prefer a passing ticket with the fewest extra commands, breaking ties by ID. Retain the initial examples without a comparison if no pair qualifies. All-recovered checks keep their original pair and never become open leads. The global inventory, unfocused brief, three-item display limit and permission model are unchanged.

**Why the search works.** Every eligible pass must contain all commands of the focus and every command of the other failure. After a miss, index passes that cover the focus by command. The shortest list for a command required by a proposed peer must still contain every possible match for that peer. Recheck the complete union against each candidate. No two passes can be combined to satisfy the condition. If the same failed set appears again, its set of eligible passes is unchanged, so the second search can be skipped. This argument assumes a nonempty failed signature and a fixed history. It establishes candidate coverage. It cannot establish that a recorded command ran the same code on two tickets.

## Evidence

The base is `e258748d`. The local candidate at `34667545` contains the measured selector. Its source digest matches the uncommitted version used in the paired measurements. All projects and histories below were constructed for these tests.

| Check | Before | After |
| --- | ---: | ---: |
| Eligible comparisons shown, parser fixtures | 3/9 | 9/9 |
| Unsupported leads on negative fixtures | 0/13 | 0/13 |
| Expected comparisons on independent CLI histories | 0/8 | 8/8 |
| Complete discovery scenarios on those histories | 0/7 | 7/7 |
| Protected focused reports retained | 19/19 | 19/19 |
| Unfocused CLI reports retained | 20/20 | 20/20 |
| Correct developer updates, one matched exercise | 2/3 | 3/3 |

The [parser protocol](protocol.md) covers all 24 orders of the original four-ticket case. They count once. The [baseline](baseline.json) and [candidate](candidate.json) recorded identical digests across 44 unfocused reports, with no loss of a preferred match. Read [the CLI holdout](cli/README.md) separately. The reviewer froze 27 scenarios on 66 tickets in ten independent project directories. A separate advisory case changed for a recovered focus with an unresolved peer. It earned no credit. The 74 calls per version all returned zero. The baseline scorer returned one because expected comparisons were missing. The checks detected no changes in saved state and no command or diagnostic markers in reports. Neither the 148 calls nor the many assertions represent independent users.

## One developer handoff

Two fresh local agents received separate copies of the same eleven-ticket project. We randomized the command packs and supplied the same guidance and three outcome sentences. A wrapper gave each agent one focused brief per ticket. The agents could neither inspect additional records under the exercise rules nor run the commands in evidence. We checked the six call receipts and compared both project manifests after the exercise.

The grader saw the reports without version labels or call traces. The rubric required the supplied outcome first. A lead needed the exact check, both example IDs, a distinct passing comparison and the investigation entry point. An invented cause, proposed fix, exposed evidence or unsupported lead failed the item. Both reports correctly withheld a suggestion where two separate passes covered different failures. Both preserved a useful comparison on a map check that had recovered. Only the revised brief let the writer name the supported notifications comparison. [Reports and grading](handoff.md).

This is one guided task with different agent draws. The exercise tested the information reaching a report when the command was supplied. It did not test voluntary discovery, a human decision, a subsequent repair or a host integration. Active developer time, model costs and release throughput remain unknown.

## Finite check and costs

A post-design [enumerator](finite.py) considered three failed tickets with three statuses and seven possible command sets each, and two pass slots with nine choices each. It compared the entire evidence result to a direct enumeration of triples. Among 750,141 inputs, 94,716 admitted an eligible comparison, 627,642 had none and 27,783 were all recovered. The baseline missed 32,472 eligible comparisons. The revised selector matched every expected result. Some normalized inputs cannot arise from an actual run. This finite check covers the selection function only.

The [timing plan](cost/PLAN.md) compared two simple searches with the baseline and candidate on 13 workloads. Each cell shows median handler CPU milliseconds over four interleaved blocks.

| History | Baseline | First by ID | Prefer contrasting outcome | Indexed search |
| --- | ---: | ---: | ---: | ---: |
| Immediate match, 1,024 peers | 5.707 | 5.695 | 5.747 | 5.724 |
| Match after unrelated recoveries, 1,024 peers | 5.573 | 38.525 | 36.633 | 6.285 |
| No joint pass, 2,048 peers | 11.409 | 144.913 | 142.786 | 12.595 |

The simple search by ID lost a preferred recovery when both choices were eligible. The other simple search and the index produced identical results on all 13 workloads. With 512 to 2,048 peers and as many passing tickets, no-match CPU time rose by a factor of 4.04 for the baseline, 13.85 and 13.58 for the simple alternatives and 4.06 for the index. The two simple searches crossed the predeclared warning threshold of nine. Distinct failed sets with large overlapping candidate lists can still require quadratic work. This benchmark ran on one shared machine alongside light CLI activity. Inventory and intent reads were supplied in memory. Startup, I/O and serialization were excluded. The revised search cost more than the original on the displayed workloads.

## Replay

Use Python 3.11 or newer and Git. From this directory, set `BASE` and `CURRENT` to trusted absolute checkout roots. The label `work` selects the expected corrected canary. The baseline finite check should return one with 32,472 misses.

```sh
HERE="$PWD"
(cd "$BASE" && python3 -B "$HERE/peer_cases.py") | diff - baseline.json
(cd "$CURRENT" && python3 -B "$HERE/peer_cases.py") | diff - candidate.json
python3 -B cli/replay.py "$BASE" "$CURRENT"
python3 -B finite.py base "$BASE"
python3 -B finite.py work "$CURRENT"
python3 -B cost/analyze.py cost/raw.json
"$CURRENT/plugins/factory/bin/sstack" improve --trial < trial.json
```

The [stored clocks](cost/raw.json) are sufficient to repeat the arithmetic. The [timing script](cost/benchmark.py) is available for new measurements. The [named outcome accounting](trial.json) groups seven fresh scenario scores, the one new handoff item and two preserved controls. This grouping was assembled after scoring. It records a review decision with no adoption authority. The discovery sources are synthetic tickets from the same fixture. The accounting cannot certify independence or combine these different units into a productivity estimate.
