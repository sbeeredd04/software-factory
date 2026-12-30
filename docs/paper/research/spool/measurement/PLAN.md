# Spool · Can a worker safely pick up a half-finished import?

A worker writes an assignment, then stops before the queue records the batch. What should the next worker trust? We predict that a single retry can recover a proven import while protecting a local file with the same name, even when the text is identical. The competing risk is that recovering one task prevents another from proceeding.

## Before observing results

Use the verified Letterpress snapshot as the control. Keep one fresh local project per history and version. For five histories stop the intake process after it writes the first ticket and before the batch index is replaced. Verify the interruption, retain the files and reopen in a fresh process. In two separate collision controls, the local ticket predates intake and the process runs without interruption. Give both versions the same inputs and permissions. No operator may reconcile a file to earn a pass.

Observe the first selection before recovery. Run one synchronization to recover, then one more to check for repeated work. Count durable import events for the target at the first opportunity. The second synchronization must report no new work. Record selection and a direct start separately. In each history attempt to start, verify and seal the supplied independent change. Preserve raw failures, including any problem in setup. A history that misses its intended interruption cannot support a recovery claim.

| History | Required outcome for the target |
| --- | --- |
| Plain | Keep the original bytes. Record one owned import. Select and start the current assignment. |
| Changed source | Apply the correction. Record one owned import. Select and start the corrected assignment. |
| Divergent local edit | Preserve the edit, surface the conflict and withhold selection and direct start. |
| Decision required | Preserve the original ticket and surface the need for a decision. Neither entry path may grant work. |
| Frozen | Preserve both the file and lock. Accept a visible deferral with neither entry path open, or one owned import with both paths open on the current text. |
| Manual local file | Preserve the file and expose the collision. No queue ownership or import event. |
| Byte-identical local file | Same as the manual case. A text match cannot prove the queue owns a file. |

A collision can leave independent local work eligible. A refusal must identify the affected assignment. Silent disappearance does not count. Across all histories require a successful intake call, an empty repeat and independent selection, start, verification and local seal. Interrupted cases also require no obsolete selection before retry, no unsafe direct start and at most one recorded import. A claimed seal is never evidence of external delivery.

## Reporting

The unit is a complete history. Use [score.py](score.py) and require every check for a pass. Report the two collision controls separately from the five interruption cases. Report the pre-retry selection check on its own and the post-retry result with only that check removed. Also report ownership, preservation, deferrals, actual starts and independent delivery by case. A successful retry cannot erase an earlier unsafe selection. A sum of checks must never compensate for lost work. No workflow expansion on a safety failure. Require a fresh independent history and regression checks before adoption.

Record elapsed time through each stage, the first usable start after restart, operator interventions, unintended replacements and independent delivery. Retain launch offsets and coordinator collection on a common monotonic clock. Report incomparable clocks or absent measurements as unknown. Separate preparation, work, repair and review. Do not impute developer effort from machine time.

These are controlled process interruptions at one boundary. They do not estimate production frequency, simultaneous writers, power loss, native agent judgment or developer productivity. One recorded import and an empty repeat cannot prove absence of unobserved writes. The supplied independent change tests whether work can advance without operator recovery. It does not measure independent design ability.
