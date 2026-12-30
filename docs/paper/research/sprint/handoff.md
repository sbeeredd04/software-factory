# Scope correction across a local handoff

**Two out-of-date decisions were reproduced and corrected.** The starting CLI opened an interrupted high-tier build after a contradictory change to its acceptance criteria. A separate run was marked done after a similar change following a passing verification. The proof used disposable Git repositories, the real Python CLI and synthetic decisions on the isolated local baseline. No live host, developer response, remote, or external operation was involved.

## Mixed request and handoff

The fixture asked for a manual spelling fix now and a threshold adjustment for new crates after approval. A separate, low-risk manual ticket was already available. As operator I interpreted “looks good” as ambiguous and “yes, only to tests” as partial. I left the high-tier ticket parked. A second session selected the manual with `next`, corrected and committed it locally, passed verification and sealed that ticket. It then recovered the same outstanding request ID and plan. The default branch stayed unchanged.

As a separate control I deliberately submitted the partial decision through `--answer`. The ordinary reply resumed conversation, but entering build returned exit 1 and `approval_required` with an unchanged run. A replacement request refused the old ID with `invalid_plan_approval`. After whole-plan approval, extending it to old crates failed. Keeping the exact original text after revising the acceptance criteria also failed. Fresh approval for the revised plan let the session enter build. The operator supplied each classification. These results do not establish that a model would classify statements correctly or show the plan to a real person.

## New failure and regression coverage

The local project accepted new crates at eight and kept the old threshold for existing crates. After full approval, the session revised `assignment --record --revise` from “Accept eight” to “Reject eight”, released the claim and handed off to a second session.

| Timing | Before | After |
| --- | --- | --- |
| Already in build | `begin` returned build and false for approval. `next` advised finishing the change. Verification later parked. | `next` advises revisiting scope. `begin` parks before further editing. |
| After a pass | `next` advised sealing. `seal` returned exit 0, sealed true and done while code still accepted eight. | `next` points to verification. `seal`, direct report and lane landing refuse with `unbound_verdict`. Verification parks with no verdict or checks. |
| Progress update alone | Unchanged control sealed. | Both the local branch and a disposable integration lane completed. |

The fix reuses the existing scoped approval. Changing the approved objective, acceptance checks or other covered inputs invalidates the previous pass. Recording an already completed merge retains the prior receipt path. Remote boundaries were tested with mocks only.

## Focused verification

- Original Warrant, plan approval and protected approval tests, 24 passed, exit 0.
- Original four-case custom probe, two passed and two failed as described, exit 1.
- After patch, `test_plan_approval.py`, `test_protected_approval.py`, `test_current_checks.py` and initial `test_remote_freshness.py`, 50 passed, exit 0.
- `python3 -m pytest tests/test_approval_resume.py -p no:cacheprovider` using an isolated base temp directory, “5 passed in 23.54s”, exit 0.
- `python3 -m pytest tests/test_remote_freshness.py -p no:cacheprovider` including the two new mock cases, “27 passed in 0.07s”, exit 0. This overlaps the preceding group.
- `git diff --check`, exit 0. Whole-project checks are separate.
- After patch, all four custom scenarios reran, “4 passed in 17.67s”, exit 0. This included unchanged scope and the independent spelling fix.
