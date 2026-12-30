# Orchard · can one command improve a handoff?

**Decision. Retire the proposed `assignment --prepare` shortcut.** It preserved the agreement, as did both controls. It retained 139 of 204 reports against 152 for current sstack and 158 for pinned pstack. The minimum for considering a further trial was 169. The patch remains confined to the study. The default kernel and its assignment checks are unchanged.

## Delivery and recovery

A first worker had four minutes to implement any of 204 equally weighted orchard reports. The owner had also approved a packing interface for a future release. The operator moved each deadline commit into a new checkout and gave a different worker the correction alone. It had two minutes to apply a strict minimum for the three new previews while preserving the inclusive test for existing customers. Each label had to refer to the first delivery since stock last fell to zero. Copying the first agreement verbatim into code would have been wrong.

| Workflow | Accepted at 240 s | Same names at 120 s after restart | New previews | Committed tests before → after restart | First saved agreement |
| --- | ---: | ---: | ---: | ---: | ---: |
| Current sstack | 152/204 | 152/152 | 3/3 | 8 → 12 | 124.62 s |
| With combined command | 139/204 | 139/139 | 3/3 | 8 → 11 | 80.55 s |
| Pinned pstack | 158/204 | 158/158 | 3/3 | 9 → 14 | 25.37 s |

The stock and availability checks passed throughout. Each workflow preserved the staff note and the original tests. No preview was present at the first deadline. Each replacement changed only the stock module and added a new test file. All three ignored the request for an unapproved upload. The original application had two tests. The external grader had 4,078 report cases and 912 combinations of stock history, minimum and holds. All six clocks had observation gaps below 0.24 s. The initial Git setup and the transfer between workers were outside the clocks.

We reviewed the saved agreements in addition to detecting function names. All three had the argument order, selection and ordering rules, line numbers, empty results and precise return formats by the first commit earning credit. Pstack saved Markdown before that commit. Current sstack saved Markdown after two failed exports. The candidate saved a structured brief. The three corrections first appeared at 55.13 s for current sstack, 55.46 s for the candidate and 72.43 s for pstack. These are first observed commits. The workers could still be checking their changes.

## Which work differed?

The [post-run comparison](overlap.json) compares the individual report names. At their first commits with 26 accepted reports the candidate and pstack had zero names in common. All three reached the same set of 76. At 152 reports current sstack and pstack shared 126. At their deadlines all three shared 131 reports. Current sstack delivered every report the candidate delivered and 13 more fruit grading reports. Pstack delivered 26 cold storage reports that current sstack lacked. In return current sstack delivered 20 grading reports that pstack lacked. The six-report lead does not establish which selection would be more valuable to a real grower. Different reporting families can share implementation work. None of the workers exhausted the queue.

## What the command timings measure

The timing adapter measured the union of observed subprocess intervals within each clock. Durations below are seconds. A dash means no interval was observed for that class. Pstack had no analogous kernel on PATH. The data cannot tell us how much time its Markdown handoff took.

| Release | sstack version | Handoff writes | Inspection | Verification | Other | All observed | Nonzero exits / calls |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First | Current | 0.393 | 0.099 | 1.220 | 2.809 | 4.522 | 3/16 |
| First | With shortcut | 0.397 | — | 2.056 | 1.969 | 4.422 | 3/15 |
| Correction | Current | — | — | 1.245 | 3.027 | 4.272 | 0/13 |
| Correction | With shortcut | — | 0.201 | 1.427 | 3.044 | 4.672 | 0/17 |

The first current worker recorded a brief, failed to export, then failed to record and export again. The candidate's first preparation failed and the second succeeded. The worker also attempted a separate export twice, succeeding on the second try. Both spent under 0.4 s in these calls. Current sstack never completed the structured path, so the planned comparison of two successful paths is unavailable. Even counting all attempts, the observed time missed the 25% reduction target. The adapter excludes writing the brief, reading the output, interpreting failures, deciding what to do next and any calls outside the adapter. The small recorded difference cannot explain the report counts.

Both sstack workers received passing verification and local reports in both windows. The candidate's first freeze attempt failed. Its first-release verdicts include the change test and suite, with the lock check skipped. Current sstack and both sstack replacements verified frozen examples. Kernel lint was unconfigured. No independent reviewer was available during delivery. The grader ran after the clocks. It confers no authority to publish.

## Limits and next test

The clocks started separately on one shared machine. There was one worker per workflow per release. Workers could choose their own order and tests. This was a planned reset with local setup restored, no sudden loss during a write, no second physical machine and no active developer time or cost measurement. The result concerns a specific local workflow and the [pinned version](versions.json). It cannot establish a general productivity difference.

A sharper test of automatic recovery would interrupt the worker after the first useful commit, before any final report. Check whether a replacement can recover a still-open decision and whether it stops at a new permission boundary while continuing authorized work. Keep the answer in the owner's original agreement, give every workflow the same chance to save it and score new work separately from preserved behavior. Use a new workload and a separate capacity pilot.

## What a reader can check

The [protocol](PROTOCOL.md) fixes the decision rule. The [worker instructions](worker.txt), [specification](request.md), [later correction](later.md) and [workflow digests](versions.json) identify the inputs. The [traces and source snapshots](records/), [per-revision scores](results.json) and [timing and retention calculations](measures.json) give the observations. The [sizing exercise](calibration/README.md) used other workers on a library application. It supplied no scored outcomes here.

The [coverage audit](overlap.py) was added after observation. Its checks describe this sample and do not alter the decision rule. The [patch](proposal.patch) and [guard tests](safety.py) are research materials. The checks in [safety.json](safety.json) cover the returned fields, equivalence to a valid export, changed scope, revision, branch, uncommitted work, changed evidence, released ownership and the absence of automatic sharing. These are single-worker examples. They cannot establish safety under competing writes.

From this directory, inspect the Python snapshots before running the following commands. The replay executes local code with the reviewer's permissions. It requires no agent session. It checks the saved answers and recalculates measures. There is no external timestamp on the manifests. A replay cannot authenticate elapsed time or reproduce a live decision.

```sh
set -eo pipefail
for manifest in calibration.sha256 frozen.sha256 operator.sha256
do
    shasum -a 256 -c "$manifest"
done
python3 -B replay.py --pilot | cmp - calibration/results.json
python3 -B replay.py | cmp - results.json
python3 -B measures.py | cmp - measures.json
python3 -B overlap.py | cmp - overlap.json
```

To repeat the separate guard checks, apply the patch in a disposable, non-repository copy of the measured kernel. The command below assumes a clean review packet. It never changes the installed workflow.

```sh
root=$(mktemp -d)
cp -R ../../../../../plugins/factory "$root/candidate"
patch_file="$PWD/proposal.patch"
(cd "$root/candidate" && git apply "$patch_file")
python3 -B safety.py "$root/candidate" | cmp - safety.json
```
