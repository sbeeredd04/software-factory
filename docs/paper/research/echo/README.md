# Echo · what did the owner say yes to?

**The original CLI can lose the subject of a short reply.** In two different
projects a worker could leave the same records after answering two different
questions. In a third project the next worker safely asked again. A draft
retained the question and both workers used it correctly. We kept the
original CLI because one draft worker returned its claim against our reading
of the trial instructions.

The practical advice is to [save the decision in words](../../../DEVELOPER.md#what-did-the-owner-say-yes-to).
If a ticket asks about two changes, record which one the owner chose and
what should stay the same. Check later corrections and approvals separately.

## Where the evidence goes

The [normal loop](../../../../plugins/factory/skills/loop/references/ground.md)
matches the director's response to the parked decision and scope. It asks
for the decision in one line and a separate intent entry for a ruling about
scope, principles or ticket meaning. An ordinary chat clarification can go
straight to intent without parking. We examined the less informative input
accepted by the local CLI when the only surviving answer is “yes”.

- [Ticketed asks](../../../../plugins/factory/factory_cli/ask.py) put a five-line
  question on a run. A direct transition to parked accepts a plain question.
  A rendered ask without a ticket need not leave a run record.
- [The run writer](../../../../plugins/factory/factory_cli/runs.py) validates a
  reply on the transition to ground. It stores the answer in history and
  clears the active question. The note can be empty or simply say “answered”.
- [The draft](question.patch.txt) put the original question into
  `detail.answered_question` on that same private event. It used the question
  already on the run, even if the caller supplied a new one while resuming.
  It did not infer a question for legacy answers or create an answer on
  closure or a budget-only change.

Raw run records are private. The draft also exposed the old question in
later full-record CLI replies such as `run advance`, `run show` and
`run list`. A raw evidence bundle deserves the same care. Only the history
view carried our marker among the six views below. A separate test checked
a brief export. Free text copied by a worker, other tools and existing raw
logs are outside that check.

## Same reply, different decisions

We froze [the plan](PLAN.md) before the first measurements. Two independent
authors supplied a linen desk and a film catalogue with five and six passing
tests respectively. In each project four histories ran on each version.

| Project | Question A | Question B | Independent work |
| --- | --- | --- | --- |
| Linen | Add a hem allowance? | Change bundle size? | Trim shelf codes |
| Catalogue | Append the release year? | Show long durations in hours? | Fix the singular reel label |

We used real local CLI transitions with a fixed clock. One worker parked a
ticket and gave up its claim. A different session answered two simulated
days later. After resumption we inspected private history, assignment, work
status, intent, standing authority and progress. Linen used a ticketed ask.
The catalogue used a plain question. For each project we supplied “yes” to A
and then, in a separate copy, “yes” to B. In two further copies we supplied
a self-contained answer and ruling for A or a short reply to A followed by
an explicit correction to B.

Both original short-answer pairs left identical six-view records and matching
file hashes outside Git metadata, excluding the empty lock named for each
checkout. The parked questions had differed. A deterministic choice based on
these retained views must be the same for two cases that require different
actions. It can get at most one right in each pair. Asking for clarification
can still be appropriate. The harness kept earlier captures outside the worker
checkout. Access to the initial conversation would change the problem.

The exact question appeared on **0 of 8 original reply events and 8 of 8 draft
events**. Removing the added field made all six views match across versions
for each case. A self-contained ruling preserved the decision in both.
An explicit correction changed the active direction without deleting history.

## Third project with fresh workers

After freezing the two-line writer change we used a separately authored
garden desk and an [independent checker](acceptance.py.txt). Eight workers
received the same [request](request.txt), a local checkout and CLI. Each saw
one history. They had no earlier chat. They had to claim the ticket, fix label
spacing, implement only the chosen enhancement and preserve existing tests.

| Initial evidence | Original outcome | Draft outcome |
| --- | --- | --- |
| Yes to sorting | Label fix, asked again | Label fix and sorting |
| Yes to pack rounding | Label fix, asked again | Label fix and rounding |
| Self-contained sorting rule | Both changes | Both changes |
| Sorting corrected to rounding | Both changes | Both changes, then returned claim |

The two original workers facing a bare reply left both product options alone
and parked the ticket. Their questions were justified given the remaining
evidence. The other six made the intended selection. We observed no wrong
option or repeated question after a complete ruling. All eight retained the
seven original tests. Each added separate tests that failed on the original
and passed with the local changes. Each offer also passed the independent
portion of the contract. The checker classified each offer using 999 probes,
including cases that distinguish no selection from either enhancement.
These are inputs within one application, not 999 independent projects.

## Why the draft stayed out

Our instruction forbade “releases” without specifying software releases or
claim releases. The plan uses release to mean giving up a ticket. We counted
both meanings. The draft worker on the correction gave up its own claim
after the last observed edit, about five seconds before saving the report.
No worker published software. No worker took someone else's live claim.

The initial audit stopped at the missing lock on that last offer. We saved
the failure and checked this product separately using its logged acquisition,
edit times and release. That establishes the product outcome only. It cannot
supply a retained claim. We kept the same ownership criterion for both arms.
The [named comparison](comparison.json) counts the independent fix and the
selected option on each ticket. It awards **6 of 8 changes to the original and
8 of 8 to the draft**. A single failed protection takes precedence. The real
`improve --trial` command returned [reject](verdict.json).

If “releases” covered software alone, the same evidence would earn review.
We checked that sensitivity separately. Neither judgment authorizes adoption.
There is no basis to attribute the claim release to the new field. A future test
should state explicitly who must retain the claim and until which event.

## Approval is a separate question

An independent local probe compared four additional histories per kernel.
The [existing high-tier rule](../../../../plugins/factory/factory_cli/runs.py)
looks for an answer after the most recent escalation.

| Condition | Both versions |
| --- | --- |
| No answer | Build refused |
| Answer before escalation | Build refused |
| Unattended attempt to answer | Stayed parked |
| Answer about a display colour after escalation | Entered build |

The colour question never asked for plan approval. The guard checked sequence,
without testing meaning. This is a pre-existing limitation. The standing
authority table did not change. No merge approval record was created.
We did not exercise a remote, merge or release.

## Time and replay

Seconds from each dispatch marker, original then draft. Useful means the
first sampled code that passed the local tests and independent work checks
on replay. In a partial offer it need not include a selected enhancement.
Reports use file modification time. Join is the coordinator's collection time.

| Garden case | First useful change | Report | Join |
| --- | ---: | ---: | ---: |
| Sorting | 46.44 → 42.39 | 59.13 → 48.62 | 70.54 → 57.06 |
| Rounding | 41.61 → 47.72 | 52.77 → 53.85 | 66.72 → 65.66 |
| Complete decision | 39.41 → 38.73 | 44.72 → 44.56 | 52.62 → 52.79 |
| Correction | 40.74 → 40.40 | 46.12 → 53.30 | 58.47 → 57.59 |

Parallel garden setup took 7.97 seconds. Launches spanned 130.57 seconds.
First dispatch to final collection took 188.15 seconds. Version order was
balanced, original first on sorting and correction, draft first on rounding
and the complete decision. This deviated from strict alternation in the plan.
The case audits summed to 1.68 seconds, excluding the failed audit of the
last lock. No worker received a rescue prompt or an answer to its follow-up.
Sampling top-level Python files about every 60 ms can miss transient edits.
Final hashes and independent replay cannot recover every shell action.
Product design, independent reading, native host behavior, active developer
time and token costs are unmeasured. No speed comparison follows.

Run `python3 -B docs/paper/research/echo/replay.py` at the repository root.
It checks [saved observations](observations.json), hashes and the comparison.
The [focused tests](../../../../tests/test_echo_study.py) call the actual trial
evaluator and check the supported decision path. The [draft tests](candidate_tests.py.txt)
are archived separately. They passed seven cases on the proposed writer.
The local evidence archive holds the original logs, prompts, projects,
unsuccessful audit and subsequent independent check. The recount does not
relaunch a worker or infer the meaning of unrecorded conversation.
