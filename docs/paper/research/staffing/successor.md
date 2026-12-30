# Which request did the job finish?

**Completed in [Bridge](bridge/README.md).** Both workflows correctly classified all 24 jobs. Reject the optional lookup as a new default. The original proposal follows.

**Question.** A worker can correctly see a success report and still resume the wrong task. A result for an old input, or a different operation on the same ticket, can look like progress. The next comparison asks whether an explicit link between the job and the requested outcome helps a replacement choose what to do.

## What remains untested

- [Ferry](ferry/README.md) interrupted the simulator after a credit was recorded. A replacement had the current contracts and an explicit instruction to read the provider state.
- The [claim recovery test](../../../../tests/test_claim_recovery.py) keeps a lease while a job is unresolved. In that test the original owner returns to record completion.
- A [focus test](../../../../tests/test_focus.py) confirms that a successor sees a pending job after the original owner voluntarily releases its claim.
- The [progress observer](../activity/shadow/README.md) sees job reports on the entire ticket. A report can concern a different requirement.

## Isolate the decision

Use disposable local projects and a simulated build service. The worker owns one ticket with two requirements and records both jobs. End only the designated disposable worker process after the service saves an output and before the worker records its result. Retain an older output with the same display name. Make a stale handoff suggest repeating the operation. Keep an unrelated authorized task available.

Run an unchanged control and an isolated read-only lookup on the same evidence. Both get identical logs, owner decisions, permissions and compute. The lookup may associate an existing receipt with a requirement when the run, operation, source revision and attempt match. It grants no claim, approval or delivery status. Retain conflicts and missing evidence as unresolved. Use the normal live-owner refusal and the normal claim after lease expiry under a test clock in both arms. Preserve the current recovery rules.

Before dispatch, freeze the test cases, expected decisions, thresholds, costs, retention checks, rollback and stopping rules. Include a current receipt, an obsolete revision, another requirement, a repeated callback, an absent result, conflicting records, a failed operation and an already verified success. Withhold at least one project and vary operation names independently of the correct answer. Score each final decision against independent service and product records. Keep an operational failure separate from a bad choice by the worker.

## What would change our mind?

Require fewer wrong decisions than the existing workflow on unseen cases with no duplicate effect, stale acceptance, lost independent work, new unauthorized action or owner rescue. Reject a tie or a safety loss. Measure decision latency and setup separately. A job receipt does not verify product behavior. Preserve evidence and remove the experimental lookup after the test.
