# Can a handoff lose work while keeping the same objective?

A brief says to count trips and transfers and lists a job called `replay-trips`.
The next brief marks the trip count complete, keeps transfers open and omits
the job. The goal, criteria and protected outcomes stay unchanged. The original
predicate raises no alert. The revised predicate identifies the missing job.
Moving the trip count to completed is allowed.

## Model

The [handoff rules](../../../../plugins/factory/references/assignment.md) allow
adding work, completing a task and reopening it. An earlier task must remain
present under either status. A constraint, decision or job must remain in its
own field. The objective, criteria and protected outcomes require exact equality.

Two named tasks each take one of three states, absent, open or completed. One
constraint, one decision and one job are independently present or absent. That
gives 3² × 2³ = 72 states. For every ordered pair, the earlier scope is fixed.
Three independent switches change the objective, reverse the criteria list or
replace a protected outcome. The all-off setting leaves scope intact. Each
version sees 72² × 8 = **41,472 comparisons**.

The [driver](replay.py) represents obligations as five bits. A task sets the
same bit whether open or completed. The reference rule calls for an alert if
any scope switch is on or any earlier bit disappears. It uses only the abstract
states. The driver separately renders the briefs, validates their shape with
both versions and calls each comparison function. For the revised function it
also checks every reported field and missing item against the abstract model.

For one task, seven of nine transitions preserve the obligation. An absent
task may take any of three next states. Either present state allows two next
states. For each binary item, three of four transitions preserve it. Thus
7² × 3³ = 1,323 pairs retain every obligation, and 72² − 1,323 = 3,861 lose
at least one. Each count occurs once with scope unchanged and seven times
with scope changed.

## Results

| Transition | Comparisons | Original alerts | Revised alerts |
| --- | ---: | ---: | ---: |
| Allowed | 1,323 | 0 | 0 |
| Lost obligation only | 3,861 | 0 | 3,861 |
| Scope change only | 9,261 | 9,261 | 9,261 |
| Scope change and loss | 27,027 | 27,027 | 27,027 |

The original sensitivity was 36,288/40,149 (90.38%). The revised sensitivity
was 40,149/40,149 (100%). Both produced zero false alerts in 1,323 allowed
comparisons. The revised function had zero mismatches on the exact set of
fields and items. In the mixed group, a scope change alone triggered the
original alert. The 3,861 losses with unchanged scope isolate the difference.

These are exhaustive counts within a small synthetic model. Seven of eight
scope settings force an alert by construction. The proportions give no
estimate of error rates on real handoffs. The comparison assumes two valid
briefs and exact text identities. It excludes paraphrases, duplicate items,
intentional revisions, prior acknowledgments, storage, permissions, recovery
and whether reported work actually finished.

## Replay

Run from the repository root with Python 3.11 or newer. The driver creates
a temporary plugin copy. The [recorded assignment module](assignment.snapshot)
is the exact source used in the comparison. The driver checks its digest
before applying the [reverse patch](baseline.json) and checks the reconstructed
source before loading either function. The [tests](../../../../tests/test_obligation_model.py)
compare the [report](results.json) byte for byte and derive the totals independently.

A later export diagnostic changed the live file's digest. Applying historical
line offsets to that file would invalidate the replay. Use `--live` to substitute
today's assignment module for the recorded revision. The additional test checks
the live digest and requires identical results for all 41,472 cases, including
zero mismatches in the exact missing items. Both runs use current supporting
modules. This comparison covers the two predicates, not a historical installation.

```sh
study=docs/paper/research/obligations
python3 -IB "$study/replay.py" | diff -u "$study/results.json" -
python3 -IB "$study/replay.py" --live
python3 -m pytest -q -p no:cacheprovider tests/test_obligation_model.py
```

## Same-checkout upgrade

The separate [upgrade check](upgrade.py) uses real CLI commands in two temporary
Git projects. The prior kernel records and exports an approved shared file,
then accepts a local update losing a constraint and a pending job. Its evidence
is fresh enough for the old export command. We leave the shared file untouched.

In the [observations](upgrade.json), the new kernel flags both fields and
refuses that local export as stale. An ordinary record of the same loss
returns `scope_changed`. Restoring the original commitments permits export
again. Both default and portable setups passed. This demonstrates one
specific upgrade with an older, intact shared file. Without evidence that
a commitment once existed, a new checkout cannot recover it.

From the original Ledger review archive root run

```sh
set -eo pipefail
study=docs/paper/research/obligations
python3 -B "$study/upgrade.py" | cmp - "$study/upgrade.json"
```

This step reconstructs the prior core using the [Ledger release patch](../delivery/ledger/release.patch).
It does not start an editor, change any live installation or give a worker a new permission.
