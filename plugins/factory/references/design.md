# Test a design before committing to it

Use this when a change crosses a boundary, changes a state transition or leaves
two plausible designs with different consequences. For a simple settled edit,
use the existing example or test. Keep the reasoning in the current ticket,
plan or test. No separate design document or extra approval is needed.

## First example

For a named change on a fresh fast build or initial full or high plan, use the
[first example](../skills/loop/references/examples.md) before changing code.
For a consequential choice, first work through the case below. Keep existing
locks intact. On a resumed fast build, cover the answer with a project test.
A retry starts from the previous evidence.

## Find the case that changes the choice

1. Start from a working example on the current system. Identify the first
   action that should behave differently and one nearby case that must stay
   the same. State the invariant in product terms. What must still be true
   after the action, and who will observe it later?
2. Compare the smallest change to the existing design with a credible
   alternative. Trace both from the same starting state. Follow the action
   through the next reader, including any durable effect. Where could the
   direct result look right while a later result breaks the rule?
3. Exercise the branch the design puts at risk. A repeated event can expose
   duplicated effects. A failed step can leave partial state. A handoff can
   expose stale evidence. Choose by the actual failure mechanism. Stop at
   the shortest sequence that distinguishes the outcomes. If tracing two
   small finite models gets difficult, [factory distinguish](distinguish.md)
   can find such a sequence. It cannot choose the policy or test the code.
4. Check contracts, active decisions and existing behaviour. Resolve technical
   uncertainty locally. If only the director can settle the outcome, apply
   [the decision guide](decision.md) and the current skill's authority rules.
   Explain the different results in that one case. Leave the design details
   to the implementer.

## Carry the decision into verification

Before implementation, express the chosen outcome in an observable check.
For a behaviour change confirm the test fails on the baseline for the intended
reason. If it also passes the plausible faulty design, look farther downstream
or choose a different action. Keep an already passing control in the ordinary
suite or assert it within the distinguishing trace. A separate frozen feature
example must itself fail on the base.

Follow the lane's freeze, reproduction and approval rules. Reuse locked examples.
If one misses a consequence within the agreed scope, add an ordinary regression
test. If it contradicts the requested outcome, follow the intent mismatch path.
Keep the original requirements for refactors, spikes and documentation.

After the change, run the distinguishing case and control through the normal
verification path. Report what you observed and any branch you could not check.
Success on one sequence establishes only that sequence.
