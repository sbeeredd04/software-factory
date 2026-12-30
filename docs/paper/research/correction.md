# What happens when the developer changes a decision?

A booking service starts with two ordinary cases. Stale unpaid holds expire, and
confirmed paid tickets survive. The developer asks to confirm free tickets immediately.
For this study the acceptance criterion also requires a confirmed free ticket to
remain valid after cleanup. A second program observes that outcome regardless of the
verifier's verdict.

Two principles agree on the old cases. The **payment** rule cancels every stale
unpaid reservation. The **status** rule preserves every confirmed reservation. A
free ticket is both unpaid and confirmed. The payment rule is wrong relative to the
specified outcome, even if it is exactly what the developer originally said.

## Method

The [driver](correction.py) reuses the [booking fixture](composition.py) in temporary
Git projects. Eight histories vary which principles the developer records, which
checks are proved, and whether the second entry explicitly supersedes the first.
All changes to the intent log and all verification decisions use the real sstack CLI.

Each executable check first has to pass on the original service and fail on a
separate planted fault. One fault leaves all stale holds open. The other expires
even paid tickets. Neither fault introduces the new free booking feature. Passing
this test establishes that a check distinguishes at least one fault. It says
nothing about whether the developer chose the right policy.

The driver freezes the same local example in each history before introducing the
new behaviour. It checks immediate confirmation of a free ticket and checks cleanup
on ordinary holds and paid tickets. It omits cleanup of the new free ticket. Two
copies of each history then receive the same two candidate implementations. One
preserves confirmed free tickets, and one cancels them as unpaid. The independent
observation runs cleanup on a fresh free ticket in both copies.

## Results

The local example passed all 16 times. The independent observation confirmed
that the first implementation kept the ticket and the second cancelled it in
every pair. The table gives the full verifier verdicts from [the recorded runs](correction.json).

| Developer history | Enforced rules | Keep free ticket | Cancel free ticket |
| --- | --- | --- | --- |
| No rule | None | Pass | Pass |
| Correct status rule in prose | None | Pass | Pass |
| Correct status rule with check | Status | **Pass** | **Fail** |
| Wrong payment rule with check | Payment | Fail | Pass |
| Add correction in prose, leave old rule active | Payment | Fail | Pass |
| Add correction with check, leave old rule active | Both | Fail | Fail |
| Supersede old rule with prose | None | Pass | Pass |
| Supersede old rule and prove replacement check | Status | **Pass** | **Fail** |

## Conditional claim and proof

Write K for a candidate that keeps the ticket. Let P and S mean that the payment
and status rules, respectively, are both active and backed by proven checks. On
these two implementations all other checks pass. The payment check fails exactly
when K holds. The status check fails exactly when K does not hold. Since any
enforced failure rejects the candidate, the decision is

**Pass ⇔ (¬P ∨ ¬K) ∧ (¬S ∨ K).**

Substituting K = true gives ¬P. Substituting K = false gives ¬S. Therefore the
verifier accepts the intended implementation and rejects the other **if and only
if S ∧ ¬P**. The [tests](../../../tests/test_correction_study.py) compare that
prediction with every observed check and verdict. Eight histories cover the four
effective rule combinations. They are controlled cases, not independent trials.

## What the developer must supply

A developer changing the rule needs to identify the stale obligation and supply
or approve a check of the replacement. The [intent log](../../../plugins/factory/factory_cli/intent.py)
retains the earlier entry. Explicit supersession removes it from active use.
The [principle checker](../../../plugins/factory/factory_cli/principle_checks.py)
treats a new principle as advisory until its check is proved. A corrected note
can therefore leave the wrong check in force or remove the only protection.

This experiment measures the local gate on supplied patches. It cannot show
whether an agent notices a contradiction, asks for clarification, writes the
right test, or finishes sooner. The policies and their tests were supplied by
the experimenter. No remote, model or production deployment was involved.

## Reproduction

From the repository root with Git and Python 3.11 or later, run the following.
The second command also requires pytest.

```sh
python3 -B docs/paper/research/correction.py | cmp - docs/paper/research/correction.json
python3 -B -m pytest -p no:cacheprovider tests/test_correction_study.py
```
