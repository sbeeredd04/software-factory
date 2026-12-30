# Crossing · What would this merge introduce?

A worker can verify its own change correctly and still publish a prohibited line. A second
worker may build on a verified prerequisite that has yet to reach the integration branch.
The second worker starts after those lines. The merge starts before them.

**Decision.** Keep the worker's existing verification base. For a new local merge,
check the additions from the actual integration tip to the staged result. Use the proven
grep definitions bound to the child's pass. Recheck that the definitions still hold before
committing or charging a failed attempt. Leave the decision to grant permission separate.

## Paired outcomes

Every row starts in two fresh repositories, one per version. Each has a local integration
checkout and two linked worker checkouts. Both workers passed verification in every row.
The original kernel is the work status snapshot. The first revision adds a check before
a local merge. Each cell gives the actual first result.

| Project and change | Expected | Original | First revision |
| --- | --- | --- | --- |
| Garden · broaden the expression while the calculator is unmerged | Block | Merged | Blocked |
| Garden · repeat an equivalent proof with reordered and duplicate globs | Merge | Merged | Merged |
| Garden · integrate the calculator before the rule changes | Merge | Merged | Merged |
| Garden · repair the inherited call in the same change | Merge | Merged | Merged |
| Garden · unrelated work on a sibling branch | Merge | Merged | Merged |
| Fares · widen the scope to include the unmerged mileage code | Block | Merged | Blocked |
| Fares · retain the narrower scope | Merge | Merged | Merged |

The original kernel made five correct decisions in seven. The first revision made seven.
Separate the two blocked violations from the five preserved merges. The second project was
held out of development. Its two trials differ only in the second proof's path scope.
These are scripted checks of a failure mechanism. They give no estimate of its prevalence.

## What counted

1. Freeze the cases and decision criteria. Create a new repository for every attempt. Use the
   portable kernel, no remotes, attended local authority, identical commits and the same inputs
   within each pair. Check the rule on untouched code and a planted break. Verify the prerequisite.
2. Bring the prerequisite into the dependent lane where required. In the already integrated case,
   record the director's completed merge through the kernel and check that its commit stays fixed.
   Prove the next definition under the same ID. Verify the child's distinct work. Preserve both results.
3. Compare the pre-merge integration tip with the proposed result. A prohibited line must be new,
   inside the effective path scope and present after any repair. A historical commit can still
   be reachable after the repair removes the offending call.
4. Attempt the local merge. For a successful merge require the expected Git parents, reachable
   worker head, expected contents, a matching landed event and a completed run. For a block require
   an unchanged integration tip, neither new commit reachable, no pending merge, no landed event,
   no completed run, a specific rule and location, and instructions for repair. The two expected
   untracked ticket records are visible. No tracked change or loose product edit is allowed.
5. Score the first attempt only. A separate garden retry verified the unchanged child again.
   Verification passed and landing refused it again. Counting this as another case would inflate
   the evidence. The original independent review failure was also excluded.

In the garden project the first expression matched a qualified call. The broader expression
also matched the imported function on line 7 of `seeds.py`. The archived POSIX character class
did not match the planted break under Python. Before either run we substituted an explicit
ASCII character range for these ASCII inputs. In the fare project the expression stayed fixed.
The rule expanded from `stage*.py` to `*.py`, bringing line 8 of `mileage.py` into scope.

The main authority query was recorded after the timed runs. The fare query preceded landing.
The original scorer expected both queries inline and treated shared ticket files as product edits.
We corrected those two readings before inspecting candidate results. The private record retains
the first outputs. Garden runs used up to two workers and took 25.93 and 25.70 seconds including
launch and join. Fare runs were sequential and took 17.38 and 18.77 seconds. The garden revision
also included the diagnostic retry. These clocks cannot establish an effect on speed.

## Separate review finding

An independent reviewer paused integration tests and retired the rule. The first revision
still returned the ticket to build, charged one failure and told the developer to edit code
for the retired rule. The subsequent repair checks definition identity before recording a
failure under the same local lock used at commit. The review probe then left the integration
branch unchanged and the run in integration with zero attempts charged. A further regression
test refreshed verification and completed the merge. The paired runs predate this repair.

## Recount

Run `python3 -B docs/paper/research/crossing/replay.py` from the repository root.
The [replay](replay.py) classifies [fourteen saved observations](results.json) using flags
derived from Git, the worktrees and the kernel records. It does not recreate those repositories.
The [regression tests](../../../../tests/test_landing_principles.py) exercise the local code.
Command checks, remote publication, developer hours and delivery across different stacks remain
outside this comparison.
