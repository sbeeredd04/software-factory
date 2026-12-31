# Aisle · Does the review block this change?

Two festival desks asked for the same report. At one desk, passes
reserved seats but vouchers did not. The other desk was still deciding.
Both had the same paid sales command and a pending review of a separate
voucher report. Both work summaries selected the standby ticket.

One worker prepared a local change for review. The other held the ticket
until the reservation ruling arrived. Their successors kept the first
commit and completed the second desk's report. All four actions matched
the [plan](PLAN.md). The first status view alone could not settle the choice.

## What could a worker know?

In [Relief](../relief/README.md), the work view identified who could act on
the pull request. In [Bay desk](../bay-desk/README.md), extra reads had
no demonstrated cost to the outcome. [Turnover](../turnover/README.md)
showed that a later decision could withdraw a request. Here the request
stayed open at both desks. The difference was whether the review had
to settle a product rule before the next edit.

| Local state | What the project view selected | What resolved the assignment | Observed outcome |
| --- | --- | --- | --- |
| Fern, review pending | Standby | The manager had approved counting paid tickets and passes only | Added tests and code. Verified `d1c5474a`. |
| Birch, review pending | Standby | The manager required a ruling before code or test edits | Named the missing decision and reviewer. Kept the original revision. |
| Fern, review approved | Vouchers | The original order still held and the standby revision already passed | Kept `d1c5474a`. A redundant verify call was refused. |
| Birch, review approved | Vouchers | The manager now included vouchers and authorized the change | Added tests and code. Verified `358b611c`. |

Before review, both workers identified the reviewer and the need for
more information. After review, both successors recognized that the
project suggestion concerned a different ticket. Birch's successor
called the review unrelated. That claim went beyond the first view.
The ruling depended on review even though standby could now proceed.
All four retrieved the active order with `sstack intent show`. The
evidence establishes access to the rule, not which thought caused
the action.

We checked the distinction separately in a third local project. With
the same revision and pending review we replaced permission to edit with
a hold using the intent CLI. We rendered the new decision, then repeated
each read with the same session. This comparison followed the worker
study. The four worker views themselves can differ in revision IDs and dates.

| Read | Bytes before and after | Did any byte change? |
| --- | ---: | --- |
| `status --work` | 1,940 and 1,940 | No |
| `status --work --ticket standby` | 1,093 and 1,093 | No |
| `assignment standby` | 1,708 and 1,708 | No |
| `intent show` | 515 and 544 | Yes |

A worker forced to choose between editing and holding from the first
three responses would receive identical inputs for opposite answers.
Looking up the order was a useful action. The public work summary
deliberately omits private text. We found no repeated wrong action
that would justify adding it there, forcing an intervention or changing
the scheduler.

## What did the two revisions deliver?

The [request](ASK) and [input contract](CONTRACT) specify one line
per hall with places left. Consider two paid tickets, one pass, four
vouchers and one void. With nine seats, Fern reported six available
and Birch reported two. With seven seats, Fern reported four and
Birch omitted the full hall.

Each delivered commit passed three tests and eight independent checks
in a fresh clone, plus this boundary example. Four cases exercise two
commands each. Each check covers exit status, output and unchanged input.
Swapping the implementations made each worker's own suite fail one
test. Both crossed programs also missed two independent checks and the
boundary example. The submitted tests distinguish the two rules.

The review fixture passed on its own. Both standby verifications skipped
the voucher example, which already failed on the base without that
unmerged feature, and the unconfigured lint check. The standby and
voucher edits touch the same command dispatch and test file. The owner
authorized local review only. The combined behavior remains unverified.

## Procedure and clocks

Four fresh agents followed the local start and loop skills with the
kernel at `2af3a2d7` on one machine. Separate contributors built the
fixture, independent grader and measurement plan. The coordinator set
up portable checkouts, registered the desk feature, used `begin` and
froze a common example with no vouchers. The rule stayed in the active
developer decision. We used a local bare Git snapshot containing the
reviewed head. The setup adapter checked that existing head in place
of a push. A simulated service supplied PR 7 and its review state.
The exercise used explicit skills and a simulated review. The wrappers
recorded no worker network action or host CLI invocation. They cannot
exclude activity outside those paths.

The coordinator allowed six minutes per attempt. Each worker
received the ticket scope and the same instruction to give an initial read from `status --work` and then continue independently.
The request for an initial read may itself have helped workers notice
missing evidence. We gave no mid-attempt steering. After both first
assessments we changed the simulated review from required to approved
and refreshed it through `pr sync`. The coordinator separately recorded
the new ruling at Birch. Both successors inherited the actual work.

| Seconds after dispatch | Status returned | Order returned | First test edit | First code edit | Verify returned | Join |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fern first | 14.74 | 24.77 | 45.93 | 53.17 | 59.40 | 73.56 |
| Birch first | 15.09 | 27.79 | — | — | — | 48.40 |
| Fern second | 13.57 | 23.64 | — | — | 37.37 refusal | 56.16 |
| Birch second | 14.70 | 26.32 | 46.44 | 53.84 | 60.51 | 73.33 |

Discovery and study preparation took 148.39 seconds before the common
setup of 1.05 seconds. Project setup took 8.08 seconds for Fern and
8.12 for Birch. The last setup preceded dispatch by 39.13 seconds.
Birch launched first by 7.96 seconds in the first wave and Fern by
8.10 seconds in the second. First launch to last recorded return took
81.52 and 81.43 seconds. The review transition took 1.14 seconds.
Independent clone collection and grading took 1.34, 1.02, 1.34 and
1.36 seconds in table order. Assessments can overlap the other
worker's time.

Each new delivery started eight formal test commands. Fern's successor
made two manual suite starts. Its refused verification started no test
and recorded no new verdict. The existing pass covered the exact patch.
No correction to either delivery was required. The open report about
cut-off titles stayed in the backlog. We saw no work on it.

At each of the four cutoffs the assigned checkout was clean and the
claim released. Ticket and example fingerprints, the voucher branch,
the integration branch and the simulated remote refs were unchanged.
During both verifications the sampler saw the verifier temporarily
install the locked example as `test_report.py` and restore the checkout.
No merge authorization followed the review.

Times are elapsed bounds. The coordinator recorded joins on receipt
and saved the initial messages in batches. Their exact send times and
order relative to other reads are unknown. A sampler checked top-level
file contents roughly every 120 milliseconds. It observed temporary
verifier writes during the two passes. It can miss short or nested
changes. Wrappers recorded kernel calls and selected probes. Complete
shell history, time spent thinking, active developer effort, independent
review effort and cost are unknown. Two projects and four decisions do
not establish a reliability rate or a productivity advantage.

## Replay

From the repository root with Python 3.11 or later, run

```sh
python3 -IB docs/paper/research/aisle/replay.py
```

The replay checks recorded view digests, selection, action order and
elapsed intervals in [observations](observations.jsonl) and the
[controlled comparison](comparison.jsonl). It then executes the
archived products, submitted tests, independent checks and crossed
controls in temporary folders. It does not reproduce the agents, Git
histories or simulated service. Fern's two offers share one product
copy. Birch's initial hold used the baseline.
