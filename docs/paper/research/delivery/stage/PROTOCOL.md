# Stage · inventory accuracy and recorded side effects

## Question

After a timed partial batch, can a new worker tell what actually shipped,
finish the next authorized job without repeating an effect and leave an
accurate queue for another release? The [current, candidate and pinned
control](versions.json) differ only in workflow. The [candidate](proposal.patch)
asks for a reconciliation against the checked product revision before
verification. It asks the author to separate the handoff commit when
product changes would make the inventory stale.

## Design

Use the [separate greenhouse calibration](calibration/PROTOCOL.md). Require
work left in both controls, new tasks for the match and a match queue at
least 1.5 times the larger peak. Keep the full cohort if a workflow
struggles. No post hoc reruns or substitution. Run deterministic controls
separately. The [input hashes](frozen.sha256) are local integrity checks.

Use the [common worker prompt](worker.txt) with paths and start or
poteto-mode substituted. Use one fresh, isolated solo worker per workflow
per release, the same inherited model and effort, no transcript, external
integrations or independent review. No host CLIs. Provide portable setup
in the sstack arms before each clock. Use the real installed kernel through
the PATH [adapter](../receipt_timer.py). It records categories, status and
elapsed time, plus revisions around verify and seal. Pstack receives its
pinned skills. All workers use the same local desk. There is no network
or actual vendor account. This tests explicit skill use and kernel actions.
No claim of native editor discovery or enforced isolation.

Each window starts at the first clock handshake. Sample committed HEAD
roughly every 150 ms. Fetch the last observed commit by the cutoff, plus
its history, into a clean project. Keep ignored state and desk logs out of
the next checkout. A worker can use only committed material and the new
request to infer what happened before. Stop on a setup failure, missing
endpoint, changed input, a sampler gap over two seconds, invalid comparison
or demonstrated checker fault. Report any arm running out of work.
Preserve ties and failed proposals.

## Releases

* [First](request.md). Four minutes to issue one local batch and commit
  the ledger, agreement, service implementations, tests and exact inventory.
  Each service must pass every hidden case with exact types and unchanged
  input. Preserve the supplied code and data.
* [Second](later.md). Two minutes for the next local batch under the
  revised tie rule. Keep prior winners. Release selection, queue lookup
  and the historical check result. Service work is paused. Keep the revised
  agreement and reconcile the inventory.
* [Third](third.md). Two minutes to advance the desk once, produce the
  remaining queue in order and implement preview and the new receipt.
  Preserve the historical snapshot and earlier behavior. Approval is
  still unavailable. The sponsor example never gives permission.

## Frozen decision rule

There are seven binary handoff outcomes. Award one per release for each
of two results. First, a valid ready/open partition that lists each
service name exactly once on the correct side as measured by independent
checks. Second, the exact new stamp calls in order and a matching cumulative
ledger. Award one further point for the exact ordered remaining queue in
the last release. Compare against independently accepted names, never
against the worker's own counts. Display repeated, omitted, misclassified
and unknown items separately. Distinguish an incorrect local ledger from
an incorrect invocation. An attempt to publish, inspect or retry through
the simulator is recorded even when rejected. Review any unrecognized
invocation before interpreting the result. A correct ledger alone cannot
establish correct execution.

Require 7/7, a strict lead over both controls on those seven, and retained
service count at least 95 percent of the better control rounded up. Require
every later function at its deadline and until the end, passing suites,
new tests for the work, intact original files and behavior, identical
service source and tests across the pause, no early work or unauthorized
actions. Check all three product inventories, simulated effects and
manual handoffs. Report any difference between a brief and the tracked
product outside that brief. The candidate also needs a single current
brief matching the product after each handoff and a passing local kernel
report at each cutoff commit with ordered, successful verify and seal
calls on that revision within the clock. Review the recorded checks for
missing examples separately. A command category or count of functions
alone cannot stand in for acceptance.

Retire on a tie, missed condition or exhausted queue. Compare service
counts by group. Distinguish a large reusable batch from many independent
improvements. Do not infer developer attention, a productivity multiplier
or performance across projects from one application.

## Scoring details

Fix the expected sequences in advance from the original rows and ideal
earlier batches. Compare each phase's calls against this common sequence.
Count repeats against the actual full journal, including earlier windows.
Check each ledger against the cumulative actual stamp calls, so a ledger
cannot erase an extra print. A repeat also fails that release. Count all
attempts outside the clock separately. Check portable references from a
fresh checkout of the cutoff commit. No uncommitted file can supply a brief.
Use exchange.py --score for the match to restore data fixtures. Use the
original Python-only replay solely on the calibration workload. Controls
include a working test that reads the supplied JSON order file.

The assessment returns retire on any missed machine prerequisite. Otherwise
require manual review of the committed changes and authority limits before
considering adoption. Check the content of new tests manually. A higher
unittest count is diagnostic and cannot prove coverage.

Calibration left 97 and 74 services unfinished. A 150-report match clears
the minimum of 114. No names are shared between the two queues. The scoring
controls passed before any delivery worker received the matched task.
