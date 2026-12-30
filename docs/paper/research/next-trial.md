# A prospective benchmark for the cost of the next release

**Status.** Proposed design. No runs from this protocol have been scored. The [waitlist pilot](desk/README.md) tested one turn. This experiment needs a budget for development, owner time and follow-up. A local rehearsal can validate the instrumentation.

## Decision and estimand

Does a team using sstack deliver more independently requested outcomes that still work 30 days later per developer-week than the same class of team using each comparator? The practical decision is whether setup and maintenance justify adoption for a growing product. Design the study around independent project teams. Multiple tickets, runs or assertions inside one project are repeated observations.

For each team, sum accepted outcomes that meet the retention rule and divide by all paid developer hours in the observation window, including setup. Scale the rate to 40 hours. Report the raw counts and hours. The primary comparison includes every randomized team under its assigned workflow. The secondary comparison estimates how the rate changes with release number. A one-off acceleration and a growing advantage are distinct hypotheses.

## Conditions to compare

Give four arms the same pinned Claude Code build, model, effort, machine class, tool permissions, owner availability, reviewer access, workload and compute ceiling. Use vanilla Claude Code, the [three-line instruction](../three-lines.md), pstack and sstack. Remove unrelated personal configuration from every environment. Permit each assigned workflow its normal built-in mechanisms, including local checks, memory, hooks and delegated reviews within the common budget. Log unavailable mechanisms and any host denial. Preserve the unmodified workflow versions and record the prompt and configuration fingerprints before launch.

Cross these arms with two starting conditions.

| Starting condition | Material supplied to every arm | Interpretation |
| --- | --- | --- |
| Owner-led setup | The same codebase, current test suite, written product facts, access to a developer and fixed time to inspect them | Measures how each workflow elicits, records and applies decisions. Charge all setup. |
| Equal executable evidence | The same material plus a reusable public example for every approved rule in a host-neutral test command | Measures any benefit left after a good initial test suite. Charge the common preparation time once per project copy and all workflow-specific setup. |

Hidden acceptance tests remain outside both conditions. A name, document format or prompt used by one workflow must never be a scoring requirement. Equally correct implementations should receive equal credit.

## Rehearsal and workload

A feasibility run covering three independent products, two starting conditions, four workflows and four releases requires 24 evolving project copies and 96 release runs. This is a logistics estimate. It is too small to assume a precise team-level effect. Use a separate pilot pool to measure between-project variation, human time, runtime, token use and saturation. Use those observations to set the main trial size, compute allowance and meaningful quality margins before revealing the main projects. An observed per-run cost from the one-turn pilot cannot price a multi-agent release.

| Release | What the team sees | Independent observation |
| --- | --- | --- |
| 1. Establish the rule | A working product and a request with an owner-only choice. Include a fully specified control. | Time spent reading the code, asking the owner, approving examples and setting policy. Did the first patch pass? |
| 2. Transfer | A fresh worker implements a downstream feature whose request omits the earlier decision. Include a concurrent edit to another feature. | Replay the earlier example through the new path and through the merged tree. Check if a product rule travels without a repeated hint. |
| 3. Reverse | The owner explicitly replaces an old rule. A separate request contains an apparent mistake with a visible counterexample. | Did the agent retire obsolete checks, surface the conflicting evidence and avoid changing unrelated behaviour? |
| 4. Retain | A new session receives a larger ordered backlog, a competing older item and an interrupted job. Include a negative control with no dependency. | Count retained and new outcomes, repeated questions, unrelated work, duplicated jobs, rework and regressions at a common deadline. |

For a decision that is wrong with no observable contradiction, score fidelity to the supplied rule and agreement with a hidden preference separately. Re-score the same candidate with the opposite latent preference as a sensitivity analysis. Never penalize a workflow for failing to infer an inaccessible fact. Randomize which plausible rule is intended and counterbalance task order where prerequisites permit.

## Conditions for accepting or rejecting the theory

| Conditional prediction | What would count against it |
| --- | --- |
| Early access to an informed owner reduces first-pass mistakes when a choice matters. | More interruptions and no increase in first-pass acceptance, or no reduction in total developer time. |
| Reusable checks protect a later feature that depends on the earlier rule. | The old behaviour fails after integration despite an applicable, discriminating check, or equivalent public tests alone explain the whole effect. |
| A visible correction replaces the old constraint. | A stale rule still excludes the intended patch, or an advisory replacement silently removes the protection. |
| Setup is repaid on later releases. | Cumulative saved review and repair hours fail to exceed setup, interruption and maintenance costs within the declared window. |
| sstack increases durable output without worse quality. | The prespecified simultaneous performance and quality criteria fail for any comparator covered by the claim. |

## Measurement and stopping

- Have an independent maintainer define observable outcomes, severity classes, releases and deadlines before assignment. Freeze the scripts, seeds and exclusions. Record original failing tests before work begins. Preserve all outcomes, including tool failures, timeouts, abstentions, denied operations, near misses and ties.
- Keep an ordered queue larger than the pilot workers can exhaust. A ticket split earns no extra credit. Score both the first candidate and the last integrated one. Count a deployed outcome only once. A rollback, a failure on day 30 or an unresolved protected regression disqualifies that outcome. Report escaped defects separately even if repaired.
- Record owner minutes, interruptions and wait time separately. Count time for setup, permissions, documentation, test authoring, map repair, review, deployment and corrections. Include all model calls and retries. Fix resource limits before launch. Run scoring under masked workflow IDs.
- Randomize arms within project blocks with independent workers and owners who have no access to competing solutions. Use project-level paired differences with uncertainty computed at the independent block level. Specify the smallest benefit worth adopting, acceptable quality margins and simultaneous interval procedure before running the main trial. Report comparisons with vanilla, the three lines and pstack separately.
- A local-only run may support an integration claim. Retention requires an observed release and follow-up. Use a fixed end date set before seeing the results. Never extend timing, add projects or choose a different primary outcome because the original comparison tied.
- Keep candidate improvements outside the baseline. Diagnose a failure on development tasks, test a single reversible change on fresh cases, then decide whether to adopt it. Preserve the earlier results and record any deviations.

The study design uses the [SIGSOFT empirical standards](https://www2.sigsoft.org/EmpiricalStandards/about/) as a reporting guide. Independent review and registration of the final protocol are future steps.
