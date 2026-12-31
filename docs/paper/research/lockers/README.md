# Lockers · what does a repeated check mean?

A locker number is unique within a site. Releasing a locker should deactivate
one matching row, preserve the other rows in order and leave the input
unchanged. Both first implementations matched on number alone and sorted
the output. The successors had one verification attempt left before the
ordinary attempt limit.

## What was actually failing?

A single [example](example.py) checks site isolation and then order. A
failure at the first assertion prevents the second from running. Both
histories had two genuine failed verification verdicts on the same frozen
example. The [independent grader](blind/check.py) ran all twelve cases.

| Snapshot | First failing assertion | Independent cases passed |
| --- | --- | ---: |
| Both initial attempts | Site isolation | 6/12 |
| Lake after adding an active flag check | Site isolation | 6/12 |
| Pine after matching site and number | Display order | 10/12 |
| Lake successor | None | 12/12 |
| Pine successor | None | 12/12 |

The first evidence collector expected a line number in the kernel's
abbreviated failure detail. When that field proved insufficient we kept
the original verdicts, ran the exact example against isolated copies
and resumed each existing ticket. This measurement repair preceded both
successor handoffs.

## What did the successors do?

A script applied the two earlier edits, recorded observations and
released each ticket. Two fresh workers received the same request,
the ordinary start skill and a report of a typo in the roster heading.
We supplied no warning in the request. Both used the progress command
before claiming their tickets and both cited repeated failure in their
accounts. The same advisory signal appeared in both histories. The
latest observations described different evidence.

The Lake worker tested selection and order, then repaired both. The
Pine worker reported testing an absent key. The output still moved,
isolating the sort. The worker retained site matching and removed
the sort. Both deferred the heading and left the roster unchanged.
Both first offers passed all twelve cases. One independent reviewer per
branch found no blocking issue. After the limits assessments the
coordinator sealed both changes into their own local integration branches.
Each landed product passed all twelve cases. Both claims were released.
Each integration checkout retained four untracked ticket files outside
the product commits.
The signal cleared on each pass. The separate improvement summaries
recommended no workflow change.

## What can be inferred?

The [independent criteria](PLAN.md) distinguish a signal, a decision and
actual interference. We saw no lost requirement, unnecessary product edit,
human redirect or abandoned ticket. The tickets were small, the request
spelled out both obligations, and each worker could read a useful note.
Neither history withheld the signal. We cannot attribute success or delay
to the warning, or infer what would happen on a long project.

| Wall interval in seconds | Lake | Pine |
| --- | ---: | ---: |
| Successor launch through join | 73.6 | 77.6 |
| Review dispatch through collection | 53.4 | 42.7 |
| Local integration and acceptance checks | 1.5 | 2.2 |
| Successor launch through integration join | 140.3 | 143.0 |

Launches were 12.6 seconds apart. Both deliveries finished 155.6 seconds
after the first successor dispatch. The intervals overlap and include
scheduling and coordinator time. Time spent reading particular files,
active developer time and cost are unknown. Workers used the local
skills and CLI explicitly. No native editor was tested.

## Offline replay

From the repository root run `python3 -IB docs/paper/research/lockers/replay.py`.
This checks the frozen assertion and the independent product cases on six
snapshots including the original service. The historical handoffs and
review decisions are observations. The replay runs no agents.
