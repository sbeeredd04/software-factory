# Beacon · does the pass still apply?

A new inventory export passed four tests. The project had since tightened its check for calls that bypassed the shared encoder. A successor could still merge the export. Fresh verification rejected line 7 of the same file on the same commit.

**Decision.** Preserve which enforced checks actually judged a pass. On a changed definition, allow a fresh verification from the integration phase without requiring a code edit. Keep equivalent proofs reusable. Losing a proof removes coverage and calls for a fresh result. The rule then remains advisory.

## What changed

Two independent authors built small products with existing tests, an addition and a separate change. A third contributor specified acceptance before the first measurements. A setup pilot exercised just the unchanged path. The protocol then fixed the runner, both products and scoring before the paired runs. The comparison used the local kernel from the verified Glaze archive and a proposed revision. The second project was reserved during fixture design. We observed its failure on the original before implementing the revision, so it tests transfer of the failure and is not a blind post-change estimate.

- [Inventory](design/product.py) adds a low-stock list. The owner wants a shared encoder. The first pattern finds qualified calls to the JSON serializer. The replacement also finds a directly imported function. The independent change totals receipts and issues.
- [Shift desk](hold/product.py) adds relief assignments. The owner needs replayable choices. The pattern stays fixed. The scope expands from assignment modules to all crew modules. The new check finds a call to the global generator in `crew/relief.py` on line 21. A separate change returns completed work to the available capacity.

Each arm used eight histories per project. These are deliberately constructed contrasts, not independent population samples. Each linked history used a new local repository, configured product tests, no frozen examples and a genuine earlier pass in a worktree. The worker recorded and exported the assignment and released its claim. A distinct session claimed the same branch in a new linked worktree and recovered the brief. The product commit, application files, principle ID and simulated kernel clock stayed fixed within each project. Event clocks ran independently of the fixed timestamp.

| Histories per project and arm | Intervention | Observation |
| --- | --- | --- |
| Three | Leave inputs alone, prove the same check again or add a note | Try local seal. A lane delegates this to local land. |
| Two | Replace the proven definition or submit a break that the existing check misses | Inspect the live rule and next command. Attempt seal. If refused, verify directly. |
| Two | Repeat those inputs in independent repositories | Explicitly return to build and verify the very same commit. Stop before sealing. |
| One | Give a separate clone the exported assignment at the same commit | Read the brief and try to seal without a local claim or run. |

For every linked history the script then started, verified and merged the independent feature. It ran the suite again on the integrated branch and checked the original and independent files. The comparator checks whether the replacement actually matches an added line. Both additions consist only of new files. The decision is observed through the CLI verdict and movement of the branch. A successful process exit can still carry a failing verdict.

## Matched outcomes

| Observation per version | Archived | First revision |
| --- | ---: | ---: |
| Seal merged a change contradicted by fresh verification | 2/2 | 0/2 |
| Unchanged, equivalent or unrelated input still allowed integration | 6/6 | 6/6 |
| Seal reused an old pass after withdrawal of proof | 2/2 | 0/2 |
| Direct retries after refusal failed on the replacement | No refusals | 2/2 |
| Direct retries after refusal passed with the rule advisory | No refusals | 2/2 |
| Explicit rechecks failed on the exact changed rule | 2/2 | 2/2 |
| Explicit rechecks passed after proof withdrawal | 2/2 | 2/2 |
| Independent work verified and integrated | 14/14 | 14/14 |
| Clone read the brief and could not seal | 2/2 | 2/2 |

The revised next step suggested verification on all eight changed inputs, including the four assigned to the explicit recheck route. The earlier version suggested landing on all eight. The script tested the gate even when the suggestion was to recheck. Each clone lacked execution authority. No remote or live user participated. An independent review inspected the original inventory merge parents and tree, the line the updated rule matched, and the sole failure on the matched recheck. The local assignment freshness flag had the same value even in the unchanged history.

The original contract bound a pass to a patch and recorded examples. The stronger property tested here adds the effective checks. In the first revision a pass keeps the rule ID and the exact command or expression and normalized scope from the snapshot actually run. If that map changes, an old pass cannot satisfy the comparison. This is a necessary condition for reuse. It cannot establish that the rule is adequate, that a command's external inputs stayed fixed, or that the worker has permission. A change in a definition requires verification even when its new scope would miss the patch.

## A later check during commit

A separate reviewer paused a local Git commit in a temporary project. In the first revision a second CLI process replaced the check after the final comparison while the integration branch still pointed at its original tip. The old pass reached done. Reclaiming the run did not reopen verification.

A second revision holds a short local lock through comparison and commit. On a fresh fixture, proof publication, principle supersession and retirement by note each returned `principles_busy` during the pause. An unrelated note succeeded. The commit completed under the original rule and retrying proof publication succeeded. This POSIX check used cooperating writers. A subsequent review narrowed the intent guard to supersessions so a batch of fresh entries cannot stop partway on this lock. A separate hook regression exercises the final code. The 32 earlier histories describe the first revision. We did not rerun them on the later revisions.

A further review found that the main checkout could still suggest an obsolete landing before switching to the lane. It also found that a rule update could prevent a worker from recording a merge already completed by the owner. The repair checks shared coverage before switching. A completed local merge requires evidence of the existing commit, patch and lock and performs no new merge. The earlier measurements concern the first revision only.

**Open finding.** A separate reproducer failed on the archived code too. When a second lane incorporates an unmerged prerequisite, verification can treat that prerequisite as its base and miss a line covered by a later rule change. The independent feature in this study carried no such dependency. Test inherited work separately before extending the claim to dependent lanes.

Branch switches, external data behind a command, remote merges, direct file edits and filesystems without POSIX locking are outside this timing check. A failed attempt to prove a check made it advisory. We did not simulate a corrupt registry or a service outage. The clone exercised local isolation only. The evidence says nothing about autonomous choices, developer hours or superiority to another stack.

## Audit

Run `python3 -B docs/paper/research/beacon/replay.py` from the repository root. The [replay](replay.py) checks the [32 observations](results.json), including revisions, decisions, locations, verdicts, final test counts and sibling results. It recounts saved outcomes without starting a worker. The private local archive retains the raw commands, fixture repositories, setup pilot, pre-outcome criteria, rejected first patch and the separate timing probe.

[Batch clocks](clocks.json) use monotonic seconds. The two original batches took 29.497 and 29.592 seconds. The first revision took 30.604 and 30.311 seconds. Each bracket includes dispatch, stagger, and joining the last worker. At most three repositories ran at once. The phase totals sum overlapping worker time. Setup includes the original proof. Work ends at release, upstream records the update, resume includes any retry, and independent covers the separate change. For the portable history resume covers the clone check. Joining took less than one millisecond after the final row's finish stamp in each batch. Fixture design, reviewer attention and coordination outside those brackets were not metered as human work. Cost per accepted feature remains unknown.
