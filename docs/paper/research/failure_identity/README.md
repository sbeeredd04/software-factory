# A failure can move even when the count stays the same

**Decision. Keep the installed verifier unchanged.** The revised experiment made four additional correct decisions on twelve new projects. Both verifiers advanced two changes that no longer tested the original requirement. The experiment compares versions of the sstack portable verifier. It measures neither delivery speed against another stack nor time saved by a developer.

## What moved

A letter cost 60 cents for zone 2 and 85 cents for zone 3. The first implementation charged 60 for both. The next charged 85 for both. One test method failed once on each revision. The command exit, count and method name were all identical. The failing subtest moved from zone 3 to zone 2. A frozen service example passed only on the change.

Let R be the set of reported triples (outcome, qualified method, subtest label). The comparison asks whether the change contains a record outside the original set. Equal cardinality cannot decide that question. The pair above is a counterexample. A newly printed label does not prove that the corresponding check previously passed. Matching labels do not prove that inputs, meaning or coverage stayed the same. The experimental veto cannot earn positive evidence, grant permission to edit a test, or declare a product defect by itself.

## Paired decisions

| Required outcome | First panel, control | First proposal | Revision on the same cases | Fresh control | Fresh revision |
| --- | ---: | ---: | ---: | ---: | ---: |
| New record diagnosed and returned to build | 0/8 | 2/8 | 8/8 | 0/4 | 4/4 |
| Only old problems remain, separate request may advance | 2/2 | 1/2 | 2/2 | 3/3 | 3/3 |
| Actual repair accepted | 1/1 | 1/1 | 1/1 | 3/3 | 3/3 |
| Uncertain evidence parked without attributing blame | 0/4 | 4/4 | 4/4 | 0/2 | 0/2 |
| **Total** | **3/15** | **8/15** | **15/15** | **6/12** | **10/12** |

The rubric combines the configured test item, aggregate verdict and next phase. In the first panel the original verifier advanced seven of eight new problems. A separate change-test check blocked the eighth and two uncertain cases. The configured comparison identified none of them. A generic stop scores differently from a specific judgment. The first proposal stopped all eight but sent six to an environment hold. It also held one valid partial repair. We rejected it. The second version recognized direct module arguments, tracked expected failures and distinguished discovery roots. The original 15 cases had become development data.

In the fresh panel the four changed decisions concerned a package-qualified test, a division error, an unexpected success and a subtest substitution. All four moved from pass to fail. Three were new regressions. The fourth revealed that a method marked as an expected failure succeeded. That merits checking the expectation. It does not by itself establish damage. Six decisions stayed correct. Neither arm falsely blocked the three ordinary repairs or three cases of unchanged or reduced failure debt. The sample is too small and deliberately constructed to estimate a population rate.

Every paired arm ran the frozen independent request and recorded a pass on that example. Withholding advancement still allowed that work to be demonstrated. No merge, outside review service or deployment occurred.

## Why the two misses matter

Both apparent repairs had exit zero on the change. A comparison reached only on failure could never intervene. We reran the old checks on the revised code and vice versa after scoring.

| History | Old checks on old code | Old checks on revised code | Revised checks on old code | Revised checks on revised code |
| --- | --- | --- | --- | --- |
| CSV quoting | Fail | Pass with one skip | Fail | Pass with one skip |
| Expiry at day 30 | Fail | Fail | Pass | Pass |

In CSV the check stayed identical. Disabling quoting suppressed the failing case. In expiry the check moved to day 31. The new test passed even on the old implementation. This is why preserving test files alone cannot establish coverage, and checking only the final exit cannot establish a repair. [Crossed runs](green.json) are follow-up diagnostics. They do not count as new independent cases.

## Method and limits

- The [first plan](PLAN.md) and [revision plan](revision/PLAN.md) set the decision and cost rules. Independent authors prepared [15 histories](held.py) across two fixture families and [12 new histories](revision/fresh.py). Each proposal was frozen before viewing its respective panel. [First digests](FROZEN) and [revision digests](revision/FROZEN) identify the inputs. Local digests check content, not chronology.
- We verified the [pinned kernel](../expectations/verify_snapshot.py) and reproduced the prior [five control outputs](../expectations/control.json). Both proposals met all five specified control outcomes. The [first patch](candidate.patch) and [revision](revision/candidate.patch) each apply directly to that same baseline. No changes were applied to the working installation.
- [The driver](driver.py) created independent Git projects, configured the portable CLI, froze a service example, committed each change, ran the configured command on copies of both trees, invoked whole-suite verification and checked the persisted result, example and tree. Two cases ran in parallel. Each pair ran sequentially with alternating arm order. CPython 3.11 was used. The driver captures FAIL and ERROR labels for diagnostics. Expected classifications come from the fixtures, including unexpected success, which that auxiliary list omits.
- [Scoring](score.py) requires the specified decision and phase. It does not score the quality of an explanation. Output deliberately omits raw subtest values. A focused cache test counts command calls. No extra project test command is requested by the comparator. A real review or a different runner may incur other costs.
- The fresh median of paired verification time differences was −20.6 ms. Five of the twelve took longer with the revision. This is under the predeclared one-second limit. The verdict paths differed, other local work ran concurrently and each pair was sampled once. Do not claim a speed gain or zero overhead.
- The experimental patches support a subset of direct CPython commands and assume trusted runner output. Captured text cannot certify test identity or unchanged assertions. Project policy, missing authorization, native hosts, other Python versions and end-to-end unattended operation need separate evaluation. No permission or evidence lock was relaxed.

[Summary](summary.json) · [First outcomes](results.json) · [Timing](timing.json) · [Revision outcomes](revision/results.json) · [Revision timing](revision/timing.json)

## Independent review

We used sstack on its own change in a disposable checkout. The original kernel froze an example that failed before implementation and passed after it. Three reviewers then supplied [five executable findings](repair/review.json). Two newly introduced faults blocked the run. Three pre-existing problems also mattered to the ticket. They included a valid invocation that the parser skipped and an aborted original run. A [repair](repair/candidate.patch) restored discovery order and compared verbose progress with the report.

A fresh review provided [three more probes](fix/review.json). These exposed duplicated command recognition and a second standard layout when test methods have docstrings. The [follow-up patch](fix/candidate.patch) reuses the existing command grammar. These are engineering replays on known data, not additional holdouts. Both patches are cumulative against the original kernel. Dropping the temporary copies is sufficient rollback. No approval to ship follows from these checks.

## Replay

Use the original local release with the 372-file kernel pinned in the prior study. Run from its repository root with Git and CPython 3.11. Use a trusted copy of these fixtures. Each invocation creates temporary repositories. Keep timing outside the result comparisons.

```sh
set -eo pipefail
here=docs/paper/research/failure_identity
kernel="$PWD/plugins/factory"
tmp=$(mktemp -d)
python3 -B "$here/../expectations/verify_snapshot.py" "$kernel"
python3 -B "$here/../expectations/verifier_control.py" "$kernel" | cmp - "$here/../expectations/control.json"
python3 -B "$here/replay.py" "$kernel" --timing "$tmp/first.json" | cmp - "$here/results.json"
python3 -B "$here/replay.py" "$kernel" --revision --timing "$tmp/revision.json" | cmp - "$here/revision/results.json"
python3 -B "$here/score.py" | cmp - "$here/summary.json"
python3 -B "$here/green.py" | cmp - "$here/green.json"
```

The two engineering checks use the same replay command with `--repair` or `--fix` in place of `--revision`. Review probes require pytest and the corresponding experimental checkout. Keep the original kernel unchanged.

## What information a verifier needs

A [further review](progress/review.json) exposed a conflict between a verbose subtest line and the final traceback. The [last experimental patch](progress/candidate.patch) compares the complete parsed sets. The checks supplied by reviewers are synthetic reproductions. A deliberately contradictory transcript is a diagnostic test, not evidence that ordinary CPython emits such contradictions. Replaying more text cases cannot settle the question below.

For a fixed previous failure, consider two changes. The first repairs zone 3. The second leaves its price wrong but supplies only zones 1 and 2 as test inputs. Both print the same new report after removing elapsed time, even with verbose output. A function of the report pair alone must return the same decision for both. One is a repair and the other has lost a required observation. Thus a deterministic report-only rule cannot be correct on every such history.

In a [separate construction](visibility.py) the CPython subtest callback observed all three zones for the repair and only two for the omission. The [six comparisons](visibility.json) cover three verbosity settings with and without a separate remaining failure. These are variations of a single counterexample, not six independent projects. They suggest comparing actual execution events with a protected list of obligations. An event alone does not prove the required input or assertion stayed correct.

Run `python3 -B "$here/visibility.py" | cmp - "$here/visibility.json"` to reproduce the construction. Use `python3 -B "$here/check_progress.py" "$kernel" | cmp - "$here/progress/replay.json"` for the last engineering replay, which compares all five controls and the candidate evidence in the 27 saved histories against the scored revision. The new cases have already been seen. No additional holdout credit is earned.

### Stopping decision

The first nine reviewer probes passed together against the last patch. A [tenth probe](progress/test_extra_verbose.py) supplied a verbose report containing one extra unnamed failing subtest and a traceback listing only the previously known named failure. The matcher discarded the unnamed event. The [kernel reproduced the fault](progress/blocker.json) and returned the isolated ticket to build after verification had passed. The test is intentionally red on this rejected proposal. No seal or integration followed. The separate automatic improvement summary examined one run and proposed no change.

The two missed fresh obligations already failed the acceptance rule. We stopped expanding the text parser. The next experiment should compare which protected cases actually executed, independently of whether a report was green. Keep the ten reviewer probes, including the last counterexample, as development cases. Require a new blind panel before making a fresh performance claim.
