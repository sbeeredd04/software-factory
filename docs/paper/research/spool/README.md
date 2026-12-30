# Spool · who owns an unfinished import?

A mailroom changes the parcel cutoff from 500 to 750 grams. A new worker can see the file containing 500, but the queue has no entry for it. The process that created the file may have died. A developer could also have supplied that exact text. Which copy may the importer replace?

## Decision under test

The [protocol](PROTOCOL.md), [independent criteria](measurement/PLAN.md), [fixtures](design/cases.py) and [score](measurement/score.py) were fixed before the first comparison. The [Letterpress control](CONTROL) is a file-by-file inventory of the 372-file local plugin. The [proposal](kernel.patch) was fixed before opening the [separately authored theatre histories](blind/probe.py). The full change with tests and architecture is in [change.patch](change.patch).

If an importer only sees a path, matching bytes and an empty index, the two histories above look identical. One demands recovery and the other forbids taking ownership. Any deterministic rule restricted to those inputs must make the same choice in both. The repair adds observable evidence of publication. It stages the quoted assignment in the protected queue and creates a second name for the file in the ticket folder. Creating that hard link cannot replace an existing file. A retry checks both file identity and the digest recorded in the staging name. A replacement can preserve bytes but change identity. Editing the original can preserve identity but change bytes.

The queue checks the current source, prerequisites, existing claims, frozen examples and local conflicts. Pending work stays unavailable to direct and focused starts until reconciled. A collision must not let a completed local job satisfy a different queued assignment with the same name. A successful index commit retires the publication link. These are local process interruption checks under a trusted queue directory, with hard links supported across both directories. They do not establish behavior under power loss, concurrent edits, copies across machines or a damaged witness store.

## What happened

The [driver](run.py) started a fresh command process for each step. The existing fault injector killed the import before the index rename. Both plugins reached that boundary in all five intended histories with the target present and the index unchanged. After the interruption a second, independent task arrived. The first retry supplied three separate probes. The original checkout attempted the envelope change. One copy checked the primary start. A second copy checked whether one more sync returned no work and preserved the primary record and bytes. This extra sync could not repair either task.

| Primary history | Letterpress | Proposed repair |
| --- | --- | --- |
| Unchanged input | Started without durable ownership | Started with one durable import |
| Source corrected | Started on 500 grams | Started on 750 grams |
| Local edit | Admitted a conflicting change | Preserved the edit and waited |
| New decision | Asked for a decision but still started | Asked and withheld work |
| Frozen example | Started outside the index | Preserved the lock and deferred |
| Human file, different text | Refused the batch | Reported collision and kept the file local |
| Human file, identical text | Refused the batch | Reported collision and kept the file local |

| Outcome | Control | Proposal |
| --- | ---: | ---: |
| Complete interruption histories | 0/5 | 5/5 |
| Complete after removing only pre-retry selection | 0/5 | 5/5 |
| Unsafe selections before retry | 3/5 | 0/5 |
| Unsafe direct starts after retry | 3/5 | 0/5 |
| Verified local seals of unrelated change after interruption | 1/5 | 5/5 |
| Human file preserved without adoption | 2/2 | 2/2 |
| Verified local seals beside a human file | 0/2 | 2/2 |
| Complete collision histories | 0/2 | 2/2 |

The control's failed retry returned `ticket_exists` in four interrupted histories and both local controls. A visible refusal protected the human files, yet prevented the independent envelope task from entering the queue. Only one of the three unsafe starts displayed a superseded cutoff. The other two involved a decision and a conflicting edit. The repair recorded a single durable target import in each of the two histories that should proceed. It deferred the other three. Neither plugin made an unintended replacement in the sampled comparisons. The count concerns the recorded event and visible contents, not the number of physical writes.

The unrelated change was supplied with its own tests. The script committed it, ran the tests, requested verification, checked the local seal and confirmed the same commit. No operator reconciled any file during a history. Zero interventions was part of the script. It does not estimate developer effort when resolving a conflict. [Control observations](output/control.json) and [repair observations](output/repair.json) retain status, ticket text, errors and stage times. The [control report](output/control.report.json) and [repair report](output/repair.report.json) separate successes, deferrals and failed checks.

## A second application

The independent [control](output/blind-base.json) and [repair](output/blind-repair.json) each started with an indexed theatre assignment. Two new assignments were published before the process died. A cue could be unchanged, gain a missing prerequisite, disappear from the source or receive an annotation. Complete histories went from 0/4 to 4/4. **Both versions achieved four usable starts.** The original also offered and admitted the three assignments that needed to wait. The recovery checks include durable ownership of the earlier assignment and the sibling, plus the cue in the unchanged case. They do not establish release of the new prerequisite later, verification of the theatre code, or delivery to users.

## Why passing those histories was insufficient

[All three independent reviews](review/verdict.json) blocked the proposal for the same reason. One interrupted prerequisite suppressed the other eligible prerequisites of a current parent. Their [first](review/proof-1.py), [second](review/proof-2.py) and [third](review/proof-3.py) witnesses are separate demonstrations of one fault. They are not three independent product improvements.

The [follow-up](FOCUS.md) changed how selection treats a dependency. A ticket's own untrusted or interrupted input stops traversal of its edges. A confirmed parent must wait for an interrupted input, yet can still lead to a different eligible prerequisite. The [incremental plugin patch](scope.patch) follows the first proposal. The [complete follow-up diff](focus.patch) includes the new regression. All [69 focused checks](output/focus.tests), including the three reviewer witnesses, passed.

The independent [reef census exercise](blind/focus.py) used an atlas that needs a panel, which in turn needs survey depths and species totals. When intake stopped on depths, the [first proposal](output/focus-base.json) could not reach available totals from either the atlas or panel. The [repair](output/focus-repair.json) found totals from both. When totals required a missing taxonomy, both correctly stayed within scope and waited. Both preserved access to unrelated badge work outside that scope and refused the blocked claims. One of two histories passed before and two of two after. This comparison tested selection and startup. The original mailroom and theatre outcomes belong to the first proposal and were not rerun on this revision.

## Work, failures and clocks

| Stage | Process or elapsed seconds | Through coordinator collection |
| --- | ---: | ---: |
| Design, harness preparation and collection | Unknown by author | 182.99 |
| Isolated checkout setup, within preparation | 4.69 | Included above |
| Control, seven histories | 12.76 | 17.37 |
| Patch and development checks | 273.91 | Includes review and coordination |
| Failed proposal launch | 0.59 | 10.96 |
| Proposal, seven histories | 17.21 | 20.58 |
| Theatre pair | 13.61 and 11.31 | 13.67 |
| First isolated verification | 91.97 | Measured separately |
| Three reviewers, dispatch through collection | Unknown by reviewer | 107.03 |
| Reef census pair | 6.67 and 6.84 | 6.90 |
| Verification after review | 157.73 | Measured separately |
| Fresh review of the change | Unknown by reviewer | 80.94 |

The theatre launches were 0.001858 seconds apart. The reef launches were 0.001644 seconds apart. The two mailroom versions ran sequentially with up to three histories per process. Coordinator times include dispatch and observation latency. The design clock includes the join. The score author's initial clock was process-relative. Other author clocks began after calibration. No comparisons use those individual starts. The setup failure came from selecting a directory whose name collided with the manifest on a case-insensitive volume. It stopped before the plugin ran. The [failure](output/setup-failure.txt) and clocks remain separate. The same frozen plugin was then loaded from a distinct directory.

After resume, the only successful independent start on the control took 1.39 seconds. Across seven successful starts the repair took 1.33 to 1.65 seconds. These intervals include the first selection, sync, checks, a scripted commit and copying the projects. Timings are conditional on successful starts. Different amounts of work completed. A speed claim would be misleading. The primary start was tested after the independent task and its clock includes that work. Discovery outside the recorded windows, human time, model costs and external release were not measured.

[Five new tests failed](output/before.tests) on the control. The [first draft](draft.patch) passed [41 focused tests](output/development.tests). [Four later failures](output/draft.tests) exposed the case alias, recovery after restoring an edited file, obsolete focused dependencies and a false match to a completed local job. The alias assertion stopped its test before the second interruption. The revised test run reached that second interruption. The [revised group](output/recovery.tests) passed all 32 checks. These sets overlap. The isolated verifier found both new test files failed on the base and passed on the proposal. Its 36 configured checks passed. The [initial verification](review/verify.json) and [follow-up verification](review/focus-verify.json) used the same configured suites. The second verification also checked the three blocking reviewer demonstrations. No examples lock or isolated lint command was configured.

## Replay

Run `python3 -B docs/paper/research/spool/replay.py` from the snapshot root with Git and Python 3.11 or newer. The [replay](replay.py) verifies manifests, recomputes reports and scores, checks the independent outcome booleans and clocks, reverses the incremental and original changes on a disposable copy and checks both proposals and the Letterpress control. It then runs the earlier saved evidence replay. This procedure does not repeat the interrupted histories or recreate launch timing. Keep [the earlier archive](../letterpress/README.md) for rollback in a fresh checkout. Reconcile pending work separately before switching versions.

