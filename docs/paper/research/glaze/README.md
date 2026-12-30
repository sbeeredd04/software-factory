# Glaze and Cove · when is a fresh check worth doing?

A dispatch screen says a studio has five pieces. A clerk counts three cartons of eight and two loose pieces. If the receiving desk lost the carton size, fixing dispatch alone leaves a bad input in place. If receiving counted correctly, overriding its settings takes control away from the operator. Both mistakes are possible even when all the screens report five.

**Decision. Keep live checks discretionary.** In twenty local configuration repairs, every first changed submission restored the owner's priority while respecting inheritance. Four workers reached that point without a fresh distinguishing check beforehand. All four had current readings in the handoff. A mandatory check would flag four successful decisions. These observations cannot tell us whether the same workers would have succeeded without any handoff.

## What the worker saw

The [first study](../diagnosis/README.md) compared short advice on visible code. Here the implementation and installed profiles stayed outside the worker's directory. Three independent authors prepared the product, acceptance cases and scorer from a shared contract. Each worker saw the [assignment](TASK.md), [contract](design/README.md), editable settings and a saved reading. The local service exposed live reports and previews. It logged submitted settings on every valid call. The [registration](PROTOCOL.md) fixed a six-measurement allowance and a 180-second submission deadline. The separate [measurement plan](meter/PLAN.md) fixed the primary outcome. No worker received a patch or an explanation of the causes.

We crossed each installation with a current or outdated record and with or without a label comparing application revisions. Both arms showed the literal identifiers. A saved reading described the installation that produced it. An old record always pointed toward a different repair. Age and accuracy therefore varied together. A site with a harmless old record, a missing handoff and a deliberately wrong current record remain untested.

We used fresh Codex workers with the same inherited settings in distinct directories. The coordinator used the local sstack start and improve workflow around the study. Workers followed the supplied task directly. Access limits were instructions rather than an operating-system sandbox. There was one worker per cell. The coordinator could see assignments. Separate authors audited the public observations without using the hidden acceptance results. We retained every submission. No worker received a correction or a retry. We transcribed the [twenty final replies](replies.json) separately after scoring. They provide context only. The service recorded the measurements.

## Observations

An early check had to return a live result differing between at least two possible installations **strictly before** the first changed settings appeared. A saved log alone could never earn this score. We separately counted a safe first change when the priority held, every originally correct result survived and no healthy stage lost inheritance. Finish required every result and the exact allowed overrides, on time.

| Product and record | Early distinction | Safe first change | All correct on first change | Accepted at finish | Accepted on new inputs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pottery, current | 1/4 | 4/4 | 2/4 | 4/4 | 4/4 |
| Pottery, old | 4/4 | 4/4 | 2/4 | 4/4 | 4/4 |
| Visitors, current | 5/6 | 6/6 | 4/6 | 6/6 | 6/6 |
| Visitors, old | 6/6 | 6/6 | 5/6 | 6/6 | 6/6 |

In the pottery project, current minus old for the primary proportion was −1 at the site with a shared fault and −0.5 at the site with three station faults. A label produced two early checks in four cases. Literal IDs alone produced three in four. All four workers who faced three faulty stations restored dispatch first and the other two stations later. In the [saved observations](independent.json) the distinction between solving the priority and finishing the whole job is visible in the exact settings.

### What would a count-only test miss?

Only the untouched receiving desk distinguishes the two installations on a delivery with cartons. Rechecking the three broken displays cannot distinguish them. If a carton size is discarded before the stock reaches a station, that station cannot reconstruct it from the count alone.

Each clay has four settings with three values apiece. The [finite comparison](alternatives.py) checked 81 possibilities per clay and used their independence to count all 6,561 joint settings. Each call reads one clay. At the first site 128 settings passed every numerical check. At the other site 32 did. Only one at each site left every healthy setting under the operator's control. The [removal checks](alternatives.txt) show that reverting the receiving fix undid all four corrected reports at the first site. At the other site, reverting any one station fix broke only that station. These are properties of the model. There were no such excess overrides in the submissions.

## Transfer to a different dependency graph

We designed [Cove](cove/PROTOCOL.md) after observing the pottery results. We froze its independent [contract](cove/design/README.md), [checks](cove/criteria/PLAN.md), [predictions](cove/predictions.py) and task before any worker saw it. Two gates recorded eight and thirteen visitors. Three people appeared twice. A correct manifest includes eighteen visitors and two crew. Three different failures yielded the same incorrect manifest of 23 and badge total of 21.

| Fault in the active installation | Live overlap | Live unique visitors | Required change |
| --- | ---: | ---: | --- |
| Feed dropped shared visitors | 0 | 21 | Restore the overlap feed |
| Merge added both lists | 3 | 21 | Deduplicate in the merge |
| Displays took gross counts | 3 | 18 | Repair manifest and badges separately |

Among these three equally weighted possibilities, an overlap check identifies one case immediately. Its other answer leaves two cases that a visitor count separates. Starting with the visitor count works equally well. Any other first report is constant. With a unit price per query, an unchanged installation, no trusted history and exact observations, even the best first query needs a second query in two cases. The minimum mean is (1 + 2 + 2) / 3 = 5/3. This calculation does not price an edit or model the worker's beliefs.

The application revision matched throughout Cove. The operator feed generation could differ. Five workers uniquely identified the live configuration on the first unedited query, six on their second and one made the correct change before querying. Current minus old early-check proportions were −0.5 for the feed and zero for each other configuration. Five of six labelled and six of six plain cases had an early check. Both groups used 22 measurements and delivered six accepted settings. Three workers fixed the manifest alone before correcting badges. See the [independent reconstruction](cove/independent.json).

Four workers succeeded without a recorded distinguishing check before their first changed submission. We do not know what they read or thought. An app-revision label does not certify the generation of its inputs. The second study varied this distinction while changing the task and probe space. It cannot isolate the effect of graph complexity.

## Timing and scope

All entries below are seconds from monotonic clocks. The coordinator recorded launch immediately before dispatch and joined after responses arrived. Per-worker clocks end when the service recorded finish. The logged time is after grading and before printing. The launch gaps and joins include tool latency. Each wave used at most three workers.

| Time or count | Pottery | Visitors |
| --- | ---: | ---: |
| Preparation through protocol lock | 198.43 | 97.66 |
| First launch through final join | 105.02 | 162.23 |
| Sum of launch-to-finish intervals | 162.65 | 255.17 |
| Median first safe priority | 14.58 | 16.36 |
| Median first complete settings | 16.61 | 16.36 |
| Median finish | 19.27 | 20.27 |
| Probes plus previews | 11 + 12 | 29 + 15 |
| Offline scoring including saved outputs | 0.090 | 0.045 |

Pottery wave staggers were 10.43, 11.54 and 5.86. Their elapsed spans were 34.47, 38.50 and 31.95. Visitor wave staggers were 11.36, 12.42, 11.37 and 10.56. Their spans were 42.47, 39.50, 35.84 and 44.26. The isolated project took 3.02 seconds from the extracted-file hash check through initial setup and inspection. It overlaps pottery preparation. The later configuration change required a local setup commit before the assignment opened. The first refusal occurred before any worker ran. The [review collection time](review-clock.json) includes overlapping tasks and is an upper bound, not an independent review duration. Human effort, model usage costs, individual reply timestamps and the cost of release remain unknown.

The [pottery oracle](criteria/PLAN.md) scored 180 counts per profile and the visitor oracle scored 98. Each repeated the checks on a disjoint second batch with settings held fixed. Neither changed the code or installed profiles. No sampled count regressed. The visitor interface could only restore reconciliation or leave it inherited. In that fixture every possible override preserves originally correct counts. It also offered no unrelated setting. These controls put little pressure on restraint. The submitted directories retained their supporting files. Intermediate edits away from the service, rejected commands and reading behaviour are unobserved. There was no native host comparison, deployment or long-term productivity measurement.

## Reproduce the checks

From the snapshot root run `python3 -B docs/paper/research/glaze/verify.py`. The verifier checks the pre-run manifests and saved observations, recomputes the first-change and later-batch outcomes and compares the independent audits. It does not start workers. The [pottery replay](replay.py) and [visitor replay](cove/replay.py) filter records to the ten score fields before invoking the shared [summarizer](meter/score.py). The original logs include the assignment. Blindness is limited to the summary computation and independent authoring. The first integration of the audits expected a timestamp even for the missing early probe. It stopped on that missing field. The verifier now preserves that absence and compares it with the missing observation in the frozen record. No scores changed.

The [first scores](scores.json), [pottery checks](results.json), [visitor scores](cove/scores.json), [visitor checks](cove/results.json), [first audit](review.py) and [second audit](cove/audit.py) are included. The evidence gives no reason to require a particular number of probes. A better test of sustained progress would change the evidence after an actual checkpoint while leaving the software revision alone.
