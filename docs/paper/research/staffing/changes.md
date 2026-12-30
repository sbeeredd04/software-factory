# Should this result change the next action?

**Completed.** [Switchyard](switchyard/README.md) preserved the decision rule and rejected expansion. The held-out history used the same application. Transfer to another project is still open.

**Original proposal.** A completed job can change one requirement while leaving the other one untouched. A useful observer should tell the worker which decision to revisit. A valid result for another task still belongs in that task's history.

[Bridge](bridge/README.md) found no mistakes with a complete snapshot and an explicit matching rule. Two later receipts in temporary copies exposed a test that still passed on old answers and failed on the corrected ones. The [existing observer](../../../../scripts/observe_progress.py) filters investigation notes by criterion, but compares job starts and terminal reports across the ticket. Its [prior evaluation](../activity/shadow/README.md) also missed a changed dependency outside the observed files.

## Compare like with like

Freeze independent sequences and the expected next decision for each observation. Give both workflows the same project, permissions, criterion-to-job links, source inputs and event order. Include an independent task that should proceed, a shared prerequisite relevant to both criteria, a missing mapping and an external dependency with incomplete coverage. Treat missing evidence as unknown and keep the original reports available.

1. Establish two pending builds on one ticket and an identically named operation on another ticket.
2. Deliver a real completion for the other criterion, an obsolete result, an exact duplicate and a late result for the watched job in varied orders. Include success, failure and conflicting evidence.
3. Change a requirement so a formerly correct result no longer covers it. Test that the worker revisits the correct decision and leaves an unaffected choice alone.
4. Preserve a legitimate investigation with no source change. Record whether a new counterexample eliminated a plausible cause. Log an unrelated finding without redirecting the assignment.

Compare the current observer to an advisory view of changed evidence for each requirement. Both may inspect the underlying records. Keep permission, claim and verification checks unchanged. Measure the time to the first correct response, stale decisions, wrong holds, missed evidence and redundant investigations. Record how much work it takes to maintain the links. A changed observation alone does not establish an agent would act on it. Test those choices separately on an unfamiliar project.

Require a reduction in unnecessary investigations without overlooking a needed response, duplicating work, losing a protected outcome or imposing a new manual rescue. Set tolerances, resource limits, independent checks, rollback and stop rules before launching. Preserve adverse outcomes. A tie does not justify adding a step to the default workflow.
