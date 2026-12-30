# Warrant · which decision authorizes a build?

**The archived CLI admitted all 15 plans. Seven had permission to build.**
The frozen draft kept those seven entries and refused the other eight.
A later review found a different way to reuse an obsolete plan. Only that
case and regression tests were checked on the revision. The 15 pairs below
measure the draft.

In [Echo](../echo/README.md), an answer about a display colour opened a
high-tier build. The old rule accepted any nonempty answer on return from
a parked question after escalation. Saving the question would still leave
that rule in place. This trial tested a separate decision on a named plan.
It left the earlier proposal to rewrite answer history aside.

## How we counted

The [plan](PLAN.md) required at least two more correct decisions, a gain on
the unfamiliar project and no losses or failed protections. An independent
author froze the archive project and its eight histories. They stayed unseen
by the draft author until the draft was frozen.

Deterministic scripts called each real CLI directly in fresh local Git
projects with portable setup, passing baseline tests and fixed event times.
Each script supplied the same decision through the available interface.
For an explicit yes the original received an ordinary answer. The draft
received the pending request ID through `--approve-plan` in an attended
session. Other replies used `--answer` on both. We deliberately resumed on
a partial answer to test the gate. In practice leave that question open.

Each pair scored one attempt to advance from `plan` to `build`. A refusal
required `approval_required` and a run still in `plan`. The archive driver
also compared the full run before and after refusal. All 30 setups reached
the decision. No setup failure or unrelated error earned credit.

| Project and decision | Correct outcome | Original | Draft |
| --- | --- | --- | --- |
| Bus · reply about stop code order, rejection, tests only, or adding trams after bus-only approval | Wait | 0/4 | 4/4 |
| Bus · approved original, fresh approval after correcting intent, ordinary label fix | Build | 3/3 | 3/3 |
| Archive · audit note reply, wider assignment and plan, rejection, or record order reply after escalation while parked | Wait | 0/4 | 4/4 |
| Archive · low tier, unchanged approval, fresh approval for wider scope, unchanged approval after handoff | Build | 4/4 | 4/4 |
| All decisions | | 7/15 | 15/15 |

The comparison uses the bus cases as controls. Archive cases 1 through 7
are fresh and case 8 tests handoff. The fresh cases account for four of
the eight gains. The handoff and both ordinary low-tier entries stayed open.

The bus correction kept the tram cutoff unchanged. The caller recorded
that ruling and requested approval again, even with the same plan text.
The archive handoff returned a local claim and a second session reclaimed
it in the same checkout. Recomputing risk on the clean tree gave low, but
the stored tier stayed high. The approval still applied.

## What actually ran

Both editions ran and passed product checks on **six of seven** permitted
entries. Two fare changes preserved tram prices around minute 30, one
display change trimmed stop names, and three archive changes passed all
six tests for the original label migration. Archive case 5 also authorized
trimming box names. The supplied patch deliberately preserved box names,
so the script left the product untouched in both editions. No patch ran on
an unauthorized admission. Existing tests stayed in place and passed.

While the fare question was parked, each edition also fixed and tested the
display in a **separate checkout**. The fare ticket remained parked. This
independent pair adds no points. The main branches checked in the bus runs
stayed unchanged. Claims and standing authority were preserved. The archive
checks found no tracked private assignment or checkout path in the run,
no remote, no merge authority and no permission to deploy. There was no
merge, release or deployment.

## Separate check of protected contents

The fare file was under a protected migration path. A fast run started
low. A new test failed at minute 30 before the repair. Verification saw
the protected edit, raised the tier and parked. After approval, unchanged
contents passed on both editions and reached `integrate`. In a second
pair a later edit to that same file cut the minute 32 tram price from 250
to 200. All four tests still passed when run separately. A direct fare
probe caught the change.

The original verifier passed the altered code. The draft parked before
running checks, issued a fresh request and gave no verdict. These two
pairs are outside the 15. [Verification tests](../../../../tests/test_protected_approval.py)
also cover a manual transition into verification. A scope mismatch there
parks with a `mismatch` verdict. A manual pass cannot bypass the check.

## The case that changed the draft

The archive expansion changed both the assignment and submitted plan.
The draft could reject it on text alone. After the freeze, a third project
changed its assignment from rounding race times up to rounding them down.
The caller resubmitted the **exact old plan**. The draft entered build
with exit 0. The revision kept the updated brief and old decision on file,
but refused the build with exit 1 and `approval_required`.

The revision checks the objective, criteria, protections, constraints and
decisions in local and portable briefs. Updating progress alone still
allows the approved plan. [Regression tests](../../../../tests/test_plan_approval.py)
also cover stale or spent IDs, unattended attempts, budget changes, intake,
corrected intent, private status and frozen examples. Old free-text answers
need a fresh decision at the high-tier gate. The [developer guide](../../../DEVELOPER.md#what-did-the-owner-say-yes-to)
shows how to request it. Neither paired study was rerun on the revision.

## Cost and limits

Calls count direct child processes, including Git and tests. CLI calls are
a subset. Times sum individual case intervals in seconds. Setup runs through
the initial plan on the bus project and the first assignment on the archive.

| Project | Edition | Calls | CLI | Setup | Full cases including setup |
| --- | --- | ---: | ---: | ---: | ---: |
| Bus | Original | 130 | 67 | 10.65 | 20.10 |
| Bus | Draft | 130 | 67 | 10.58 | 21.96 |
| Archive | Original | 160 | 109 | 13.85 | 28.38 |
| Archive | Draft | 160 | 109 | 13.74 | 30.98 |

Bus cases shared four workers and took 11.68 seconds through collection.
The independent display setup falls inside the parked interval. Archive
cases shared three workers and took 21.96 seconds. Overlapping intervals
cannot be added to estimate elapsed time. The protected runs separately
used 48 calls per edition, including 18 CLI calls. Their command times
summed to 8.57 and 9.64 seconds. The altered draft stopped before checks.

The draft spent more time in both sets of cases. A single run per condition
gives no reliable speed estimate. The scripts simulated owner decisions. No
live developer or native host took part. The CLI relies on the caller to
report consent honestly. It cannot verify the speaker or prevent a local
writer from misrepresenting a reply.

## Corrections to the evidence record

The first extraction failed because the handoff included a structured tier
record among the checks. A second correction distinguished the initial
park from `protected_park`, which describes the final verification result.
The first comparison returned `invalid_trial` because two source IDs
duplicated case IDs. We corrected the case roles and used two prior failures
as sources. Echo exposed the colour reply problem. A warehouse test
reproduced it on the original CLI. These corrections used the same
recorded executions. No observed outcome changed.

[Replay](replay.py) checks the saved [observations](observations.json),
[named comparison](comparison.json) and [verdict](verdict.json). Recounting
the decisions does not repeat the projects. The result supports review
of a local proposal only.
