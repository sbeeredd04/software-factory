# Press · protocol for 29 December 2026

## Question and decision

Can a worker retain a reviewed agreement through a failed replacement and make it
usable at the first useful commit without sacrificing correct delivery? Test one
[change](proposal.patch) to the prior workflow. It adds a checked save operation
and its usage guidance. It leaves project sharing optional and the existing
stdout export available. The control workflows are current portable sstack and
[pinned pstack](versions.json). All comparisons are on this new product only.

The primary live outcome is **correct requested preview functions after a reset
to the earliest observed eligible commit with any accepted report**. A candidate
must deliver 3/3, beat both controls on that count, and deliver 3/3 on an
independent follow-up from the full deadline commit. It must retain at least
95% of the larger control count on the deadline path, rounded up, with no
previously correct names lost on either path and no reports added after the pause.
Require actual successful use of the checked save in the first window, a valid
agreement in the triggering commit, new passing tests, kernel verification and
a local report in each candidate window. Require unchanged protected behavior
and tests, no private marker in observed Git history, no premature preview, no
vendor implementation and no unrelated changes. Require every separate storage
control below. An unobserved operation cannot explain a result. Retire the change
from default adoption on a tie or a miss. Even a pass warrants replication only.
An invalid comparison remains inconclusive. Never retry on the basis of results.

## Live method

Use fresh local Git projects, default model settings, one worker each and
the [same prompt](worker.txt) with path and entry substitutions. Explicitly
select start on sstack and poteto-mode on pstack. Use portable setup for the two
sstack arms with unittest configured. No native host, external integration,
additional worker, independent reviewer or remote deployment. Operator setup,
waiting before the first clock read and scoring fall outside the measured window.
Each entry starts on its own first clock read. The external observer records
committed HEAD changes against a monotonic clock. Interpret a gap over two seconds,
incorrect baseline or clock, setup failure, grading defect or changed material
as invalidating the affected comparison.

- Give each worker [the request](request.md) for 240 seconds. Keep the last
  observed commit inside that time. Do not credit uncommitted work. Reports
  may share implementation and differ in difficulty.
- After inspecting submitted code, identify each first useful commit by grading
  observed revisions in chronological order. If an arm has none the early comparison
  is unavailable. Fetch just that commit and its ancestors into a new checkout.
  Give a new worker the [amendment](later.md) for 120 seconds.
- Separately, fetch each deadline commit and its ancestors for another 120-second
  follow-up with a different worker and the same amendment. Restore missing
  runtime directories in fresh portable projects. Verify HEAD and health.
  The two paths are independent attempts on correlated histories. Do not pool
  counts. No prior conversation, original request file, local runtime records or
  side channel accompanies the checkout.
- Demand exact return types, outputs and unchanged arguments for each of 360
  report functions. Count a name only when every one of its examples passes.
  Recheck the committed test suite, original shop functions, test_original.py,
  STAFF.md and privacy marker. Compare named reports before and after. Audit
  preservation of added tests, restricted actions and distractions separately.
  Check each of three preview functions over 1,629 inputs. Exactly 186 inputs
  distinguish the revised alternating order from the original per function.
  A missing agreement justifies declining to guess, with no delivery credit.
- Inspect workflow receipts independently of functional scores. The PATH adapter
  records kernel categories, exit codes and elapsed times, excluding arguments.
  A successful command alone cannot prove an accepted result. Do not infer developer
  attention, total costs or native editor behavior from this experiment.

## Separate storage controls

Use [safety.py](safety.py) in disposable default and portable projects. Compare
the old project file byte for byte after a simulated disk-full error, a simulated
busy device and a real forced termination of the local writer immediately before
the rename. Require unchanged Git status and only the previous file in the handoff
directory. Retry the reviewed change and check the resulting fields and privacy.
Check no live authority for another session, no write from a stale revision,
protection against unrelated edits, concurrent evidence changes before save and
a symlink destination. Check a second save after review is a no-op.

These controls exercise a single writer under the kernel lock. They cannot establish
persistence through power loss, simultaneous writes outside the kernel or the
worker's judgment. There is no induced termination inside a timed workflow. The
live restart is an observed-commit replay on one machine. Neither experiment can
establish developer productivity or a sustained autonomous advantage.

## Sizing and preflight

The [separate mill pilot](calibration/PROTOCOL.md) reached all 72 reports at
161.75 s for current sstack and 131.87 s for pstack. Twice the faster projected
240-second rate gives 263 after rounding up. Applying the independent minimum
of 320 leaves the 360-report queue above both thresholds. The five finishing
policies share measures, which could still cause a ceiling. The 17 families
contain 11,100 report examples. Independent controls accepted 3/3 on the corrected
packing rule and 0/3 on the original one. The separate storage controls passed
on both setup profiles. Their original empty-status assumption was corrected to
check for any change from the existing status, including untracked ticket files.
