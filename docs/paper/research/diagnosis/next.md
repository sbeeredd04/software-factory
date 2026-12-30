# How could an agent tell which change is worth making?

[Sixteen short repairs](README.md) reached the same final quality with and
without explicit diagnostic advice. That result applies to visible local
defects. The harder test concerns the next decision when evidence is split
across days, tools and workers. This page describes a proposed experiment.

## What is the missing information?

Suppose nine screens fail after a policy change. Here are three different
ways the same list of red checks can mislead a developer.

- All nine screens read the same stale record. Fixing it once resolves nine
  symptoms. The nine reports are correlated evidence.
- Three callers pass the wrong units to a correct shared function. Changing
  that function for all callers breaks a previously correct consumer.
- The owner replaced the policy. The implementation reflects the current
  decision and the test fixtures still reflect the previous one.

The current authority determines which behaviour deserves protection. A
dependency map suggests where to look. A distinguishing example identifies
a useful next action. Each step can fail independently.

**A small proof about the evidence.** In the [packing pair](inputs/first/answer.md)
let C be either the shared calculation or its callers, equally likely. Let T
be the public test transcript. Both versions give exactly the same T.
Therefore any rule given only T picks the same distribution of answers in
the two worlds. If it picks the shared calculation with probability q, its
average success is (q + 1 − q)/2 = 1/2. Repeating T cannot improve this.
The answer to `lots(8, 8)` is 2 in one and 1 in the other. Conditional on
these two possible programs it identifies C perfectly. The transcript
offers zero bits about that choice. The extra call offers one. This uses
[Shannon's entropy](https://doi.org/10.1002/j.1538-7305.1948.tb01338.x).
The agents also had the source. This bound applies to the restricted
observer alone. It cannot quantify the model's understanding.

A new test can give a useful negative result. Removing one change while
holding the others fixed asks which behaviour depends on it. This is
related to [isolating a failure-inducing difference](https://www.st.cs.uni-saarland.de/papers/tse2002/).
Our [reversions](removals.json) test one function at a time. They do not
enumerate all patches, interactions or alternative ways to satisfy the spec.

## When should sstack intervene?

Use only when the decision is unresolved. Avoid a required report for every
edit. Read the active goal, protected behaviours, current decision and live
jobs from the existing record. Compare the next proposed action with them.

1. **Evidence.** Name what observation could make a different repair preferable.
   A failed prediction can retire one explanation with no new source code.
2. **Choice.** Of the authorized options, compare direct repair, a small
   discriminating test and a question for the owner. Only the owner can
   decide a missing product preference. If the same repair wins for every
   plausible answer, an extra investigation has little decision value.
3. **Intervention.** When the evidence supports a shared cause, predict
   which outcomes will recover and which must remain unchanged. Try it
   reversibly. Rerun both groups and inspect the unexplained remainder.
4. **Continuity.** Save the decisive observation against the current
   requirement and revision. Keep incidental issues separate. If a
   later ruling changes the premise, reopen only conclusions that used it.

A controller needs three distinct signals. Delivery is a newly accepted
outcome that survives rechecking. Diagnostic progress is an independently
supported change in the action or set of plausible causes. A wait is an
unresolved prerequisite with a known condition for resuming. Missing
evidence means unknown. These states should not be combined into one
percentage or used as a basis for automatic termination.

For a possible probe, compare the best expected retained result after
each answer, weighted by the chance of that answer, with the best
available action now. Subtract the price of the probe in the same units.
This is a design criterion. No probabilities, cost conversion or optimal
policy have been fitted. Permission and safety remain prerequisites.

## Which explanation survives a long task?

First calibrate with unfamiliar programs where the base worker sometimes
fails. Include a simple case where intervention only adds work. Freeze the
larger comparison before exposing the held-back projects. Vary one factor
at a time in matched independent checkouts. Give all arms the same budget
and authoritative facts. Make a correct resolution possible in each case.

| Explanation | Controlled change | What would count against it |
| --- | --- | --- |
| Missing evidence | Put a decisive passing comparison in view or one lookup away | Retrieval rises but the same wrong action follows |
| Irrelevant context | Match length and placement, swap neutral text for plausible unrelated tickets | Off-goal edits and decision quality stay stable |
| Superseded intent | Change which of two rulings is current and vary whether the handoff labels the replacement | Workers keep following the current ruling either way |
| Misleading progress feedback | Compare ordinary continuation cues with evidence tied to a named criterion | Equal repeated work, interruptions or accepted outcomes |
| Mistaken causal model | Give both workers the same evidence, offer one a contrast between caller and helper | More probes with no reduction in mistaken repairs |
| Process overhead | With the same checks, remove the extra diagnostic instruction | The lighter route loses retained results on unfamiliar projects |

A later release must change an adjacent feature and introduce unseen inputs.
Record the first useful observation, first correct repair, unnecessary edits,
reopened failures, owner interventions, missed permissions, checks retained,
active developer minutes and compute. Test for a harmful broad edit even
when nine outcomes improve. Report by project and release. Do not count
nine correlated symptoms as nine replications.

## Design for a stronger model

sstack already has a [kernel and module manifests](../../../ARCHITECTURE.md).
Keep state transitions, authority, durable commitments, verification records
and recovery rules in the kernel. Place replaceable choices behind narrow
interfaces. A diagnostic module can read an authorized snapshot and return
an observation to seek, its cost, the possible answers and which actions
would change. It can also return no recommendation. It should hold no
permission to write project state. The kernel remains the sole writer.

This boundary follows [Parnas's information hiding](https://www.cs.lafayette.edu/~gexia/cs301/resources/parnas.html).
An independently replaceable module contains a decision likely to change,
such as which diagnostic a new model needs. The [SWE-agent study](https://arxiv.org/abs/2405.15793)
motivates measuring the interface as well as the model. Neither source
establishes that this particular module will pay for itself.

**First removal test.** The [build step](../../../../plugins/factory/skills/loop/references/build.md)
calls a cleanup skill when available. The [skill's own rubric](../../../../plugins/factory-design/evals/unslop-behaviour/graders/rubric.md)
requires an invocation. That is useful for checking routing. It makes a
clean omission incapable of winning a test of value. Keep the routing test
and grade the product independently.

Compare automatic invocation, callable on demand and omitted guidance.
Use identical checks for all three. Count unwanted changes, missed
cleanup, preserved public documentation and escaped regressions. Record
exact model, host, module version, actual use, time and tokens. Repeat on
fresh, resumed and already-clean work for every model upgrade. Choose a
minimum worthwhile saving before the comparison. Move a default to
on-demand only when savings replicate without losing protections or
retained outcomes. Test combinations when two modules can substitute for
each other. Keep the previous configuration for rollback. No default
changes are authorized by this design note.
