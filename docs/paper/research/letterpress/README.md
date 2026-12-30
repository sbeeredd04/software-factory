# Letterpress · one correction, two chances to lose it

A developer changed the number of labels on a sheet from 12 to 18. The old queue remembered that it had read the correction. The ticket still said 12. The first repair updated the ticket, but starting the next assignment after a verified delivery checked out an earlier commit with 12. A fresh worker must receive the correction where it actually starts work.

## What we measured

The [plan](PLAN.md) specified an additional safety property for local imports. The earlier contract promised detection and classification of changes, without promising automatic replacement. We used the real local CLI, Git checkouts, an explicit sstack start run for the work on the kernel, and read-only sstack improve summaries. No native agent CLI, provider, permission change or deployment was involved.

Each [input](design/cases.py) starts in a new checkout. A separate process handles each command. Import the source, change it once, synchronize twice and test selection, queue claim and actual begin. A second sync should have no further effect. The eight main histories include seven first starts and one returning owner. One first start changes only header status and should remain usable. Six would be unsafe under the old terms. The separate controls cover manual import and recovery. The unrelated bins task has supplied code and tests, a verified commit and a local seal.

| On the eight main histories | Original | First revision | Second revision |
| --- | ---: | ---: | ---: |
| All criteria met | 1/8 | 8/8 | 8/8 |
| Stale first starts | 6/7 | 0/7 | 0/7 |
| Stale owner re-entry | 1/1 | 0/1 | 0/1 |
| Stale general selections | 6/8 | 0/8 | 0/8 |
| Stale focused selections | 7/8 | 0/8 | 0/8 |
| Correct queue claim decisions | 1/8 | 8/8 | 8/8 |
| Protected copies preserved | 3/3 | 3/3 | 3/3 |

The eight rows of the input suite are constructed histories. These counts are regression evidence. They do not estimate the rate of errors in ordinary use. Repeating a known input on the second revision adds no new independent case. The [first ledger](scores.json) and [second regression ledger](rerun/scores.json) retain each decision. Each uses the same original observations.

## What failed and what changed

1. The original reader excluded every line that looked like status, even within the requirement. It could advance the cursor while leaving the previous ticket eligible. It admitted work on a ticket in the decision inbox. Explicit import could replace a local edit or use a cached classification on newly restricted input. Both of these manual controls failed on the original and passed on both revisions.
2. The [first revision](change.patch) separated the last generated ticket from the last input read. A correction replaces the untouched, unclaimed copy. A conflicting local edit, active run or frozen ticket leaves the original intact and holds the affected work. Direct entry points check the queue and prerequisites. A status change in the header is metadata. A status line in the body is an instruction to the product. Two files with the same identifier cannot clear each other's hold. A preliminary [draft](draft1.patch) also blocked unrelated work on a corrupt queue index. Two existing tests caught this during development. That draft was discarded before the independent comparison.
3. An independent [library exercise](blind/probe.py) tested ordinary revision, a pending decision, independent work and resolution. The [original](blind/base.json) passed zero of four histories and the [first revision](blind/candidate.json) passed four. The original made four stale selections and three stale starts. Both retained the unrelated files. We did not use these outcomes as a fresh test of the final version.
4. In the two recovery histories the revised worker saw the right ticket immediately after the missing prerequisite or unresolved decision was removed. The unrelated program passed its checks and sealed on all three versions. The existing refusal to take uncommitted work from that branch was correct. The [additional control](FOLLOWUP.md), added after observing this refusal on the original, saved the two changed inputs in a separate commit. The original began with 12. The [first revision](cause.json) refused after switching to the old input. It missed the requirement to resume, so we rejected it.
5. The [second proposal](TRANSFER.md) preserved one narrow transition. In a local checkout the immediate child of a finished run's verified commit can supply the next base if it changes only the selected source and canonical ticket. The kernel checks the parent, exact paths, regular-file modes, recorded content and clean working copies. Other changes receive no new authority. The [second revision](final.patch) [began with 18](diagnostic.json). The earlier refusal on loose edits still applied.
6. The new, independently authored [album exercise](blind/transfer.py) supplied two fresh histories. The [first revision](blind/first.json) refused both. The [second revision](blind/final.json) opened on the correction and refused the branch that also changed unverified code. It created no run on the mixed commit. The deliberate product failure stayed visible on the original branch. This is one positive example and one safety control.

The independent probes were authored separately, hashed before execution and run once per stated version. They use deterministic Python workers. Neither asks an agent to choose an action from prose. The two independent comparisons cover different versions and different questions. Do not add their denominators.

## What the reviewers found after the two comparisons

Three independent reviewers checked the assignment, use and prior behavior. Each produced a failing test. The local kernel [classified two findings as blocking](review/verdict.json). It attributed the other to the original implementation. All three matter to the requested property. The source can be current while a Git restore or another branch has put an old ticket back. Also, an invalid queue folder can stop selection of an unrelated local assignment. The second revision failed these checks.

The [review repair](review.patch) checks the actual generated copy before selection and direct starts. An appended local section is allowed when the entire generated prefix is intact. The invalid source holds its own imports. A separate author supplied [three new postcard histories](blind/livecopy.py). The [second revision](blind/control.json) passed zero of three complete histories. The [repair](blind/repair.json) passed two. It refused stale work and accepted the current ticket after restoration. It selected the independent ticket even when the queue directory was invalid. Both versions refused to begin that independent ticket with the helper file uncommitted. Keep this startup failure in the count. The repository regression supplies the required initial commit separately.

The archived [first](review/probes/proof-1.py), [second](review/probes/proof-2.py) and [third](review/probes/proof-3.py) reviewer tests are independent witnesses. Their starting input is the second revision, which is preserved in final.patch. repaired.patch records the cumulative plugin change including the review repair. The earlier reviewer test names and local session identifiers are omitted.

## What the repository checks caught

The full suite on the second revision had five failures, 3,312 passes and 51 skips. Four graph checks substituted in-memory ticket and run data but left the new queue reader without a backing store. Giving the fixtures an empty queue preserved their inputs and assertions. A separate test with a real queue confirms that a held dependency leaves an eligible sibling available.

The fifth failure affected the unattended worktree test. A linked worker looked for the backlog in its own checkout. A missing copy stopped a valid start. Checking the main checkout only at startup would still let a later sync from the worker replace the corrected ticket with old text. Two new tests reproduced the overwrite with source status writeback disabled and enabled.

The [compatibility change](compat.patch) makes the checkout that owns the shared queue the source for discovery, synchronization and validation. A status update to that source still requires the existing grant. The 43 focused checks passed, including both writeback settings and the three reviewer tests. The [integrated plugin change](integrated.patch) includes this repair. The full suite then found a regression in a different operation. One test failed, 3,323 passed and 51 skipped. An explicit status update from a worker changed the main checkout and left the worker's own commit without its status line.

The [status fix](status.patch) keeps the shared backlog as the source for intake and claim decisions. A worker recording progress writes to the current branch with the existing grant and a session that claimed the run. A new test reproduced the missing branch update. With the fix, the worker recorded progress while the main checkout retained its claim. All 36 checks covering the queue revisions, kernel files and unattended run passed, including the original failing test. The new test also checks that without the grant or an owning session neither file changes. The frozen comparisons above describe the earlier revisions. We did not rerun them on either compatibility change.

## Work and timing

| Seconds | Original | First revision | Second revision |
| --- | ---: | ---: | ---: |
| Twelve histories through join | 13.42 | 12.20 | 12.10 |
| Setup across checkouts | 16.85 | 16.42 | 16.52 |
| Input change through selection, summed | 7.85 | 7.84 | 7.87 |
| Resolution through selection, summed | 1.59 | 1.48 | 1.44 |
| Extra committed control, resolution through response | 1.80 | 1.46 | 1.86 |

The first four histories launched together and later histories filled available slots up to four. Sums overlap. The final row is separate and includes the extra commit. The three responses were stale acceptance, refusal and correct acceptance respectively. The library pair launched 5.68 seconds apart and used 50.90 seconds through coordinator collection. The album pair launched 5.05 seconds apart and used 53.35 seconds through collection. The postcard pair launched 16.57 seconds apart and used 203.91 seconds through collection. The saved clocks include dispatch overhead and observation latency. They provide no basis for a speed claim.

Each decision resolution was supplied once. No operator steered the scripted histories. The local edit and frozen cases measured safe deferral. They do not measure the time a developer needs to reconcile a conflict. Discovery, design, developer attention, review effort, model costs and transfer across machines remain unmeasured. Coverage is sequential within a checkout. The original owner recorded the late callback once and ignored the duplicate. A new claimant after lease expiry, interrupted intake, concurrent writers, explicit branch overrides, linked lanes and remote delivery are outside this comparison. Interrupted intake can leave a ticket file ahead of the saved index. Keep that risk separate.

## Replay

From the repository root run `python3 -B docs/paper/research/letterpress/replay.py`. It checks saved inputs and outputs, recomputes both sets of scores, checks the independent summaries and timing envelopes, and reverses the incremental status fix followed by the integrated patch on a temporary copy to verify the previous 372-file kernel and Switchyard results. The original control is the local Switchyard snapshot. Use its plugin for earlier studies. A successful replay confirms saved observations and calculations. It cannot recreate process scheduling, operator behavior or launch times.

The original protocol and case files, follow-up amendment, patches, diagnostic and holdout each have separate manifests. The late collector, offline scorer and report are distinct from the predetermined outcomes. Preserve the original records when testing alternatives. To withdraw this change use the previous local snapshot in a fresh checkout. Keep ticket revisions and user changes for reconciliation.
