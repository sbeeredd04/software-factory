# Would I pay for sstack?

Review of the 29-page working draft *How Coding Agents Can Learn from Rework*. Section references follow that draft. The [revised paper](README.md) incorporates corrections. The measurements below refer to the versions actually studied. This is an internal review, independent of any conference or journal.

**5/10 as an empirical paper. Major revision.** I would use the investigation and verifier examples in a design review. I would decline a recommendation to standardize the entire workflow across a team on this evidence. The strongest unresolved alternative is a developer who writes three lines of guidance and one good regression test.

| Dimension | Judgment | What would raise it |
| --- | ---: | --- |
| Importance of the question | 8/10 | Measure a decision a team actually has to make, including when to remove the workflow. |
| Argument and organization | 6/10 | Give each study a single claim, comparison, unit, result and way the claim could fail. Separate the human cost question from diagnostic file counts. |
| Formal reasoning | 7/10 | Keep the proofs. Connect each premise to an observation or explicitly mark it as an assumption. |
| Comparative design | 4/10 | Compare complete current workflows on the same host and add a minimal control with the same executable checks. |
| Evidence of additional value for developers | 3/10 | Measure attention, setup, review, maintenance and work retained after a handoff. |
| Reproducibility | 7/10 | The executable studies are useful. Historical aggregates cannot establish which individual runs were excluded or how much each cost. |

These are editorial judgments. The overall rating gives greatest weight to evidence for the adoption decision. A corrected manuscript can be more credible without making the product more valuable.

## The strongest argument for skipping the stack

Consider a small change with a clear contract, an existing test suite and one developer who owns the code. The agent can read the contract, run a failing example and make the change. An extra reader, a duplicate decision record, a feature map and an approval trail all take time. A stale rule can even make the right change fail verification. Any benefit must pay for those costs **relative to what the developer already does**.

- **On simple work, overhead can dominate.** The [historical cost table](counts.md) has four small projects with three repetitions each. All three methods passed 12/12. Early sstack reportedly cost 3.2 times plain Claude Code. The 10-task pilot tied 9/10 at 5 times the cost. One harder run scored 36/46 against 38/46 for plain at 3.6 times the cost, with only 45 tasks common to both arms. The next run scored 39/51, 36/51 and 38/51 for sstack, plain and pstack at 1.7 times plain's cost for sstack. Model, versions and samples differ. These historical cost ratios cannot price a current installation.
- **On ambiguous work, a cheap substitute nearly caught up.** In [H64](research/intake.md) the three lines gained eleven first passes over plain. The full stack gained twelve. On the six requests held out from development the two methods tied 6/6. It remains possible that either is meaningfully better. A team can try [the reminder](three-lines.md) before taking on the rest.
- **On repeated work, a dedicated test may be enough.** A rule with one implementation and an obvious regression check can live in the normal test suite. A registry needs to earn its upkeep by finding affected consumers, retiring obsolete checks or preserving a decision across a change of owner.
- **On fast prototypes, interruptions can be the bottleneck.** A perfectly timed clarification has value only when its answer changes a consequential action. Asking about a reversible choice the developer delegated consumes attention. A prefilled value can make a worker appear competent even when it missed the rule.
- **On larger products, a wrong map can scale a mistake.** Traversal can find exactly the reachable checks on the recorded graph while omitting a real consumer. Exhaustive verification of an outdated rule can reject the one change the owner now wants.

The best candidate for sstack is a team repeatedly losing an expensive behaviour across releases, especially when ownership changes. Start with a specific loss, identify the smallest intervention capable of preventing it and measure the work it adds. Retire the intervention if the normal process catches the same errors more cheaply.

## Detailed review by claim

### 1. Clarification and the owner, §§1–4

| Priority | Finding | Consequence and repair |
| --- | --- | --- |
| Major | The title promises learning from rework. The abstract combines asking, testing, investigation and deadlines. | A reader could infer autonomous improvement. The revision asks when the workflow pays. It identifies who proposed the changes and separates each outcome. |
| Major | [H58 and H64](research/intake.md) used the same 24 requests and 18 informed development. A prepared kernel, instructions and review facilities varied together. | Keep the two studies separate. Use new products and hold every other input fixed to attribute effects to a component. |
| Major | First delivery was the most favourable point for sstack. In H58, pstack went from 3 to 20 passes and sstack from 19 to 21. | The planned four-pass final lead failed. Report all 24 after the opportunity to revise, including unchanged submissions. |
| Major | Four requests were reworked under sstack, twenty under pstack. The extra 3,966 words imply about 248 per difference of one revision. | Nobody measured reading, writing or repair minutes. The ratio is descriptive. A long question and a trivial fix could reverse the economic result. |
| Major | A scripted owner recognises the expected choice and can give an answer on cue. The decision to pause is itself an outcome of the assigned workflow. | Comparing only agents that paused selects different groups. Randomize access to a reply separately from the workflow if the question is the value of the reply. |
| Major | The [loan desk study](research/desk/README.md) changes the supplied record. It cannot answer the worker. | Agreement after explicit replacement tests obedience. Failure on the opposite hidden preference illustrates indistinguishable inputs. Neither estimates conversational learning. |
| Major | The [40-session pilot](research/questions/README.md) advertises an available owner, offers two operators and includes a visible product decision. All four conditions succeeded on every answerable sequence. | The intervention missed its improvement criterion. Test discovery of a conflict hidden among plausible consumers. Include a settled case where the current default is wrong. |
| Specific | In the [follow-up fixture](research/questions/shadow/fixtures.py), the staffing contract depends on live versus dry-run. The preview route is `cast-v2`. The registry lists `roster` and `staging` separately without mapping that ID to either. The scaffold already picks `people`. | Retaining the default can earn the right answer. Cross the source mapping and the default independently in fresh cases. Preserve the historical score and mark the ambiguity. |
| Specific | “Tickets sold to a group” may already suggest tickets. In the [follow-up](research/questions/shadow/README.md), coders agreed on 16/16 pivotal questions and only 13/16 full labels. | Label a recommendation separately from a request and an actual policy change. One disputed classification changes the advancement decision. Publish both readings. |
| Specific | The entry skill requires a fresh reader once a record exists. It also told an attended worker to wait before building while the decision guide described safe independent progress. | The revised [start skill](../../plugins/factory/skills/start/SKILL.md) limits disputed work and permits explicitly requested independent work subject to existing checks. Reader latency and the behavioural effect remain unmeasured. |

### 2. Verification and design, §§3 and 5

| Priority | Finding | Consequence and repair |
| --- | --- | --- |
| Major | The one-half bound assumes two equally likely, mutually exclusive requirements and identical evidence. | This limits guessing. It gives no probability that a worker will discover the fork, ask well or implement an answer. A common acceptable patch would break the premise. |
| Major | The value-of-information inequality supplies no observed utilities or estimates of interruption cost. | Use it to choose cases where a question matters. A count of questions alone rewards needless interruption. |
| Major | The [16 verdicts](research/correction.md) come from eight histories crossed with two fixed candidates. | They check a stated implication within a model. Report false rejection of the right patch as well as acceptance of the wrong one. The owner can also be wrong. |
| Major | All [12 workers](research/design_flow/workers/README.md) supplied a useful final example. Zero submitted the example before the policy. The file-only setting could not run a freeze command. | Message order gives an observable order of edits. It cannot reveal thought order. The [rearranged replay](research/design_flow/workers/ordering.md) shows what the check enforces. Test actual use on unseen work. |
| Specific | The [65,536 comparisons](research/design_flow/grid.md) enumerate ordered pairs of labelled two-state machines. Thousands share machines and equivalent behaviour. | They establish coverage for the stated alphabet and state bound. Their frequencies cannot estimate real defects or how often a developer overlooks a case. |
| Specific | The [feature graph](research/graphs.json) measures reachability conditional on edges supplied. The current traversal selected more checks. | Test missing and stale edges separately. Include time spent keeping the graph accurate and running additional checks. |

### 3. Speed and retention, §6

| Priority | Finding | Consequence and repair |
| --- | --- | --- |
| Major | The small applications tied at 26/26. [Quay](research/delivery/quay/README.md) tied at 56/56 with 3/3 correction functions for every workflow. These reports share one underlying representation. | The independent unit is the worker and project. There were no 56 independent projects or 56 deployments. Keep the grouping proposal retired under the prespecified rule. |
| Major | [Folio](research/delivery/folio/README.md) tied at 160/160. On [Atlas](research/delivery/atlas/README.md) pstack passed 250, prior sstack 249 and cost ordering 245. The controls left at most one extra operation available. | Keep cost ordering retired. Check headroom on a separate calibration project. A 13-operation lead requires both controls to leave at least 13 operations unfinished. The extra project was chosen after seeing the first tie. |
| Major | The first complete commit was observed at 132.4 s for the proposal and 147.7 s for prior sstack. Kernel passes arrived at roughly 157 s and 149 s. Reports arrived at 163 s and 153 s. | The sign changes with the finish line. Use the same external cutoff for comparisons across stacks. pstack supplied no directly comparable kernel event. |
| Major | At one minute pstack had 14 reports and both sstack entries had zero. At two minutes the candidate and pstack had 42 each. By four minutes all tied. | A convenient cutoff can manufacture a headline. Keep the original deadline and publish the [full timing record](research/delivery/quay/timing.json). |
| Major | **Every deliberately damaged copy still earned full marks.** The correction suite omitted two successive cancellations at different docks. | All three originals passed the extra input. The [post hoc probe](research/delivery/quay/stress.md) finds one fault mechanism in the evaluator. It neither invalidates the observed score nor identifies a bug in the submitted products. |
| Specific | The 22.7% reduction in summed time to a complete commit concerns two selected clocks. A timer repair affected another trial. | Keep denominators explicit. Avoid translating commit latency into throughput. The interruption analysis assumes a particular stopping distribution. |
| Specific | Projects were preconfigured. Installation, native hooks, independent approval, deployment and later maintenance were outside the timing window. | Charge project setup to the build. Show installation separately. Record review time even if it occurs after the cutoff. |

### 4. Workflow improvement, §7 and appendix

| Priority | Finding | Consequence and repair |
| --- | --- | --- |
| Major | The [investigator](research/investigator/README.md) went from 33 observed reads to 9 and from 13,323 to 6,640 bytes on three simple histories. The compact index supplies the comparison identifier. | All diagnoses were already correct. An index that names the needed file makes retrieval easier. Give pstack the same compact evidence as a fourth cell to separate index value from instruction value. |
| Major | A passing check called `test` can refer to a different command. | [Matching by recorded command](research/investigator/matching.md) improved retrieval from 1/16 to 16/16 placements and declined the absent match. Same commands may still use different environments. |
| Major | Higher completed counts concealed a lost feature. | [Named outcomes](research/retention.md) rejected all 175 losing pairs in a four-feature enumeration. Of 82 previously unflagged losses, 54 were on hold and 28 were referred to review. None had permission to auto-adopt. |
| Major | The developer supplied the mechanism and edits. A review verdict neither changes the deployed workflow nor establishes compounding gains. | Keep “autonomous improvement” and uniqueness claims out. Compare revisable and fixed workflows on unseen projects after charging the investigation and retest cost. |
| Specific | A finite decision grid can be correct with malformed values outside the grid. The reporter accepted some matching invalid branch fields and bad pull request numbers. | The [added tests](research/ship.md) cover 24 further cases. Checking local evidence still cannot establish a live deployment. |
| Specific | Repeated failures can loop through retries outside a single budget. | In the [transition model](research/temporal.json), parking counts as a stop. A transition bound provides no guarantee of successful delivery or elapsed time. |

## Smaller consistency and replication issues

- **Versions.** The earlier comparison used pstack `48669ee`. Later work pinned `515153c`. H58 and H64 also used different kernels. Name the adapter and host for each comparison. “Latest” will go stale.
- **Precision.** One exclusive win in 24 gives +4.2 percentage points against the short reminder. The exploratory interval spans −16.6 to +23.8. A two-sided p-value of 1 cannot establish equivalence. Use the matched counts and round once. The shared-workload mean is 12.425 to three decimals. Rounding the prior Quay time directly to tenths gives 147.7 s.
- **Denominators.** Reworked requests, owner decisions, passed reports, passing tests, files read, session seconds and developer minutes all measure different things. Keep units in the caption or column header. Never pool them into an overall win rate.
- **Advisors.** Access varies across experiments. The design pilot recorded the flag in 10/12 sessions. One prior investigator run had an opaque advisor response. Treat local read totals as observed local evidence only.
- **Trace limits.** A tool name does not show all content read. A recorded commit is a lower bound on work observed by that point. An early check can reject a late submission without making a worker choose an example sooner.
- **Reconstruction.** An old patch no longer applied to the evolving working tree. The [recovery path](research/delivery/README.md) now uses a fixed Git base and checks plugin digests. The offline kit replays the scored artifacts. Historical checkout reconstruction still requires Git history. Historical matched counts cannot recover private raw transcripts.
- **Formatting.** Identify a table by its population and unit. Distinguish a decision to refer for review from adoption. The manuscript, supplement and study-specific figures have separate numbering. Use the [exhibit index](BUILD.md) when changing a result.

## What to do next

1. Run the [one-hour pair](research/hour/README.md) to learn where each workflow wastes the operator's time. Keep the rubric hidden. Record failures and uncertainty separately. Do not retrospectively change either score.
2. If both pass everything, increase difficulty on a **fresh** app. If either loses an existing behaviour, preserve the smallest reproducing history and test whether one shared regression check would have prevented it.
3. Compare the cheapest sufficient alternative. Give the same tests and product knowledge to the reminder, plain host and pinned pstack as to sstack. Run each workflow in its intended host. Predeclare the primary endpoint and how a failure disqualifies work.
4. Reserve the team-wide adoption claim for the [repeated-release design](research/next-trial.md). Publish developer hours, retained behaviour and compute separately. An attractive result on one pair can motivate this experiment. It cannot replace it.
