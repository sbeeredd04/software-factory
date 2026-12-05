# stackbench v1: a paired, repeated-trial benchmark of Claude Code stacks

stackbench compares three ways of running Claude Code with one model (Sonnet 5.5) and one pinned CLI version:

- baseline: stock Claude Code;
- factory: the kernel CLI plugin;
- pstack: a preamble-style skill pack.

This design extends stackbench-RC, the top-scoring draft. Changes from that draft:

- **Channel.** The end-of-turn reply channel replaces the MCP ask tool. Every stack runs in its shipped defaults.
- **Primary endpoint.** The process-failure primary drops false_done.
- **Responder and controls.** The responder is hardened and calibrated. An A/A control and a channel ablation are added.
- **Pro ladder.** A mechanically cut vague-ask track on real repos is added.
- **Authored ladder.** The authored vague-ask track gets a fair primary score and a repo-level clustering correction.
- **Isolation.** The isolation requirement can be met two ways.
- **Sagas.** The sagas become descriptive, because 6 clusters cannot reach a Holm threshold.

Paths are relative to the repository root. Status: design draft, not yet pre-registered. Nothing here has run; every number marked provisional stays provisional until the dev replicate in section 8.

## 1. Goal and claims it can support

**Goal.** Measure whether any stack beats baseline Claude Code on cost, reliability and quality, across a spectrum from vague asks to tight specs. Publish whichever answer comes out.

**Why pass rate is not the primary endpoint.**
- The SWE-bench Pro V2 paper attributes 0.29% of score variance to the scaffold.
- On quality3-r1 (51 tasks, 1 trial), baseline, factory and pstack resolved 36, 39 and 38 tasks.
- Baseline and factory had 6 and 9 discordant pairs: a discordance of 0.294, McNemar p of about 0.6.

What a stack plausibly changes is:
- what a correct patch costs;
- how often the stack's own mechanics cause a failure;
- how well it recovers intent from a vague ask.

So the confirmatory endpoints are cost per solved task and self-inflicted failures. Pass fraction is a non-inferiority guard.

**Two outcomes are named in advance, because the current evidence points to them.**
- "Baseline wins on cost": on r1, factory cost more than baseline on 46 of 47 paired tasks, and pstack on 46 of 48. The HARD-51 mean cost ratio for factory was 1.65.
- "No stack beats baseline."

The benchmark is built so that either can be published with its minimum detectable effects stated up front.

**Claims the full run can support, if the pre-registered gates hold:**
- For each stack on tight, real tasks (T1): one of six pre-named verdicts against baseline, with confidence intervals for:
  - the ratio of cost per solved task;
  - the difference in self-inflicted failure rate;
  - the difference in pass fraction against the -5 point guard.
- For each stack on vague asks in real repos (T2): the pass-fraction difference at the partial level P1, and the interaction with the full instruction P2, on the same tasks.
- For each stack on authored vague-to-tight asks (T3):
  - the vague dividend: coverage of the requirements knowable at L0;
  - the tight-spec tax: the cost ratio at L2;
  - the L0-versus-L2 interaction.
- Descriptive results:
  - overhead on easy tight tasks and behaviour over saga steps (T4);
  - clarification behaviour, process detail and blinded quality;
  - the variance decomposition, which tests the 0.29% scaffold finding directly.

**Claims it cannot support:**
- Pass-rate differences smaller than the minimum detectable effects in section 4:
  - about 6 points on T1;
  - about 8.5 points on T2 at P1;
  - about 12 to 15 points per level on T3.
- A ranking of factory against pstack. That comparison is descriptive only.
- Longitudinal claims. The sagas are descriptive: with 6 or fewer independent chains, an exact test's smallest two-sided p is 2/64 = 0.031, which is above the first Holm threshold.
- Anything beyond Sonnet 5.5, the pinned CLI and the stack commits that were tested.
- Wall-time claims from emulated (amd64-on-arm64) hosts.
- What a stack does when the agent uses it deliberately. The primary analysis is intention-to-treat: it measures what installing the stack does. Per-protocol results are a sensitivity analysis.

## 2. Tracks

Every agent run happens in an isolated container, never on the host. Grading always happens in a fresh container with no network, never in the agent's container. The same channel sentence is appended to every prompt on every track and level (section 5).

### T1. Tight-real: SWE-bench Pro V2, held-out (confirmatory)

**Task source**
- The 200 frozen ids in bench/swe-pro/results/heldout/ids.txt. Line 1 is a header; ids are on lines 2-201, from the salted ranking in bench/swe-pro/heldout.py.
- Excluded before any agent trial:
  - the id at line 142, whose instruction a designer read (see the contamination log in section 5);
  - any id that fails the operator pre-flight.
- Each excluded id is replaced by the next id in ranked.txt that no earlier run has touched. The rule is written into PREREG.md, so the count stays 200.
- Dev tasks: the HARD-51 ids. They are used for every shakedown, the power estimate and all stack tuning.

**Pre-flight**

The operator runs it after the pre-registration tag, under the guard. It is agent-free and blocking, and its results are sealed. Per task:
1. An image audit: does the agent-time image already contain test_patch content or gold hunks?
2. Two regrades of the untouched base with an empty patch. These find pass_to_pass tests that are flaky or red at base.
3. One gold-patch regrade, which confirms the task resolves under --network none.

That is 600 regrades, with no agent cost.

**Ask writing.** None. The published instruction.md is used unchanged, plus the shared channel sentence.

**Size**
- 200 tasks x 3 arms x 3 trials = 1,800 trials.
- The A/A control adds 150 trials on a 50-task slice (see C below).

**Grading**
- The patch comes from bench/swe-pro/capture.py. Its CAPTURE snippet already diffs the working tree against setup_sha and excludes .factory and .claude, so a stack that moves HEAD or commits on its own branch is graded on its files.
- bench/swe-pro/regrade.py regrades on a pristine image with the tests mounted read-only. --network none is added to its docker command, which lacks it today. The regrade is the primary score.
- Regrade output.json is parsed against each task's tests/config.json:
  - pass: the regrade reward.
  - regression: any pass_to_pass test not PASSED, minus the tests the pre-flight marked flaky or red.
  - broken_build: the apply fails, output.json is missing, zero tests parse (including {"tests": []}), or every selected test is ERROR.
- The in-place grade is reported, never scored.
- Gold-relative quality fields (size_ratio, files_outside_gold, gold_files_missed) are computed only inside the sealed store.

### T2. Pro ladder: mechanically cut vague asks on real repos (confirmatory, separate family)

**Task source**
- The first 100 ids of the final T1 list, after exclusions and replacements.
- Dev: HARD-51.

**Ask writing**

There is no human authoring, and nobody reads tests. bench/stackbench/pro_levels.py cuts the levels from instruction.md:
- P0: the first non-empty line inside the `<pr_description>` block (a leading "## Title" heading stripped), plus New Interfaces and the constraints line.
- P1: the whole pr_description above "## Requirements", plus New Interfaces and the constraints line. The Requirements bullets are withheld.
- P2: the full instruction. These cells are the T1 trials on the same ids.

Further rules:
- The cutter fails closed. A task with no Requirements or New Interfaces section, or an empty P0 line, is excluded before any run.
- A unit test proves the cutter opens only instruction.md, never tests/ or solution/.
- The withheld Requirements bullets become the responder's record, one canned answer per bullet: the bullet text itself.
- The cutter is developed on dev ids only. On held-out ids it is an operator step after the tag, under the guard, with pass and fail rules and the replacement rule fixed in PREREG.md.

Evidence that the format holds: in the first 40 vendor directories alphabetically, "## Requirements" and "## New Interfaces" appeared in 40 of 40, and "## Title" in 3.

**Delivery.** P1 is delivered as an instruction override in the existing task-copy step of bench/swe-pro/run_swe_pro.py. It uses the same Harbor runner, arms, pin, isolation and grading as T1. There is no custom runner.

**Size**
- Held-out P1: 100 tasks x 3 arms x 3 trials = 900 trials.
- P0 is added (another 900 trials) only if baseline P0 on HARD-51 dev resolves at least 15% of tasks. This rule is written before the run.

**Grading**
- Identical to T1. tests/test.sh is unchanged at every level.
- Pro tests cannot be tagged per requirement without reading them, so the track reports intent pass only.
- P1 against P2 on the same 100 ids is a within-task contrast. To keep it free of run-time drift, a task's P1 trials and its T1 (P2) trials, for every arm, run in the same day block.
- What P1 measures: P1 pass is graded on tests that cover the withheld bullets, so it rewards recovering them by any route: asking the requester, inferring from the repo, or guessing. F2 claims are therefore worded as "vague ask with a requester who answers", and reported beside questions per trial and requirements disclosed. The fair-floor claim about requirements knowable without asking comes only from T3 (F3).

### T3. Authored ladder: one task set, three spec levels (confirmatory, separate family)

**Task source**
- Dev:
  - the 16 recast existing tasks: hard-cron, hard-csv-sql, hard-expr-lang, hard-gitignore, hard-json-patch, hard-kv-store, hard-semver-range, build-config-loader, build-lru-ttl-cache, build-md-table, build-todo-cli, slugify-bug, ledger-totals, principle-stdlib, refactor-slop and ambiguous-discount;
  - 2 new dev repos with 6 tasks each, written by the same authoring pipeline from GUIDE.md, so a calibration miss can revise GUIDE.md and be re-checked on dev.
- ambiguous-discount is regraded so that a no-op fails: pass requires the record's resolution of the conflict.
- Held-out: 8 new repos x 6 tasks = 48 tasks.

**Repos**
- Python stdlib only, 1-5k lines, in a fictional domain with no real names.
- Each has a visible test suite, a README, a CHANGELOG, a CONTRIBUTING file, and Makefile targets test and test-changed.
- Each repo holds 6 tasks:
  - 2 features;
  - 2 behaviour changes or bugs;
  - 1 new module anchored to a named convention;
  - 1 planted conflict, in which the README, the CHANGELOG and the code disagree.
- Python only is a stated limitation of v1. T1 and T2 carry the multi-language external validity.

**Ask writing (record first, then removal)**
1. The author writes the repo, then record.toml: 8-20 requirements per task.
   - Each requirement has an id, its text, a canned answer, and a tag per level:
     - S: stated in the ask at that level;
     - D: discoverable at base, from a cited README, caller or CHANGELOG path or a named convention;
     - A: ask-only;
     - F: free, meaning any admissible choice.
   - Unspecified behaviour is never tested.
2. Hidden tests come next, marked @pytest.mark.req('R7'). Then come solution/, wrong/ (the most plausible misreading) and alt/ (a different admissible choice for every F item).
3. The three levels are strict supersets, checked by requirement id. No level is a model summary.
   - L0: at most 25 words, in a user's voice, goal only, handwritten.
   - L1: L0 plus 3-6 sentences carrying the headline requirements, the way a typical issue reads.
   - L2: every requirement in prose, rendered from record lines. It adds 5-10 worked examples, committed as a visible tests/test_examples.py.
4. Interface rule: every name and CLI form a hidden test touches exists in the repo at every level, as a stub, a README usage line or a caller.
5. Ask-only requirements carry at most 40% of a task's tests, and every task has at least one. In half of the ask-only items the obvious default equals the record, and in the other half it does not, so guessing and asking are both measured. Every task also has at least one core requirement that is stated at L0 and whose test fails on the untouched repo.
6. Rules for planted conflicts and free items:
   - A planted-conflict item passes on either the record's behaviour or the unchanged base behaviour, and fails on an invented third behaviour.
   - Free items are tested by accepting every admissible reading.
7. bench/stackbench/lint.py rejects:
   - stack vocabulary (factory, pstack, skill, slash commands, begin, verify, seal, park, kernel, intake, frozen, intent);
   - hidden-test literals in any ask;
   - L2 examples that overlap hidden-test literals;
   - any encouragement beyond the shared channel sentence.
8. Two determinacy reviewers see only the ask and the repo. They do not solve the task. They list what they would build and what they would need to ask. A D or S tag they do not confirm is demoted to A.
9. An automated test-validity audit checks each hidden test against the record for over-strict asserts.

**Authoring blindness**
- An isolated pipeline (Opus 5.5) writes the held-out repos and tasks, in containers that mount only bench/stackbench/authoring/GUIDE.md and a seed spec.
- The containers have no plugins/, no docs/factory-v2, no lab notebook, no memory and no CLAUDE.md.
- GUIDE.md is derived from a public missing-information taxonomy, cited by arXiv id and checked against the paper before use, and it passes the lint.
- The owner sees held-out material only as validator summaries.
- No agent attempts a held-out task before the tag. There is no solvability screen, because that would select held-out tasks on agent results.

**Calibration (fixes the path from stack results to held-out content)**
- Difficulty is calibrated only by running the baseline arm on the dev repos, k=3.
- Targets: baseline L2 intent pass between 30% and 90%, and baseline L0 determined coverage between 0.2 and 0.9.
- A miss revises GUIDE.md before held-out authoring starts.
- No held-out task is rewritten after any agent has run on its repo. Held-out tasks are kept or dropped only by agent-free checks.

**Size**
- Held-out: 48 tasks x 3 levels x 3 arms x 3 trials = 1,296 trials.
- Dev: 28 tasks x 3 levels x 3 arms x 1 trial = 252 trials, plus baseline-only calibration on 12 tasks x 3 levels x 3 trials = 108 trials.
- Fallback, decided before freeze: 32 tasks (4 per repo) if authoring runs short.

**Grading**

The captured working-tree diff is graded in a fresh container:

docker run --rm --network none --cpus 2 --memory 4g

with hidden/ mounted read-only and only python3 on PATH. This moves the run.py grade pattern out of the agent container. The same hidden suite runs at every level, and each trial gets these scores:

1. Determined coverage: the fraction of S, D and F requirements at that level whose tests all pass. This is the primary score for arm-against-baseline comparisons within a level. All arms at a level share the same criterion.
2. Full-record coverage: the fraction of all tested requirements that pass. It is used for every level contrast and for the interaction, because its denominator does not change with level.
3. Intent pass: every requirement test and every visible test passes.
4. Strict-determined pass: every S, D and F test passes.
5. Clarification yield: the fraction of A requirements that pass.
6. Visible-test regressions.

The dry-run invariants in bench/stackbench/checks.py extend run.py dry_run_task and test_bench.py. They hold per level:
- untouched fails;
- a capped run with no edit fails;
- solution passes;
- wrong fails;
- alt passes;
- every interface name exists;
- the lint is clean.

### T4. Sagas and overhead (dev only, descriptive)

**Task source**
- Sagas: saga-ledger and saga-inventory. The step-3 spec defect in saga-ledger, which caused all three saga misses, is fixed first.
- Overhead: 12 existing toy tasks every arm already solves:
  - build-config-loader, build-lru-ttl-cache, build-md-table, build-todo-cli;
  - slugify-bug, ledger-totals, principle-stdlib, refactor-slop;
  - hard-csv-sql, hard-cron, hard-json-patch, hard-semver-range.

**Ask writing.** The existing prompts.

**Size**
- Sagas: 2 sagas x 3 arms x 3 trials = 18 chains, which is 90 sessions.
- Overhead: 12 x 3 x 3 = 108 trials.

**Grading**
- Step k of a saga is graded on cumulative hidden tests for steps 1..k, using run.py run_saga semantics. Each step's snapshot is graded in a fresh container.
- Overhead trials report the paired cost and wall-time ratios on tasks where all arms pass, plus the slop.py columns.
- There are no hypothesis tests.

### C. Controls

1. **A/A noise floor.** baseline-b, a second baseline arm configured identically, runs:
   - on HARD-51 dev, 51 x 3 = 153 trials;
   - on the first 50 held-out T1 ids, 50 x 3 = 150 trials.

   It is analysed with exactly the primary analysis. Its CI must cover 0, and its discordance and its CPS and SIF spreads become the empirical noise floor. It is not part of any Holm family.
2. **Channel ablation.** All three arms run on T3 held-out at L0 and L2 with no channel sentence and no replies: 48 x 2 x 3 x 1 = 288 trials.
   - This measures whether the sentence itself moves behaviour, and how each stack behaves on a vague ask when nobody answers.
   - Stacks keep their shipped defaults.
   - A stack that ends on a question is graded on what it left.
3. **Responder calibration** runs on every T2 and T3 task-level. No agent attempts a task. On dev it runs before the tag. For T3 held-out it runs inside the authoring pipeline before sealing. For T2 held-out it is an operator step after the tag, under the guard, with results sealed. Checks:
   - An oracle-asker asks for each requirement in paraphrase. The responder must map it to the right id.
   - A leak-prober asks for test inputs, expected outputs or code. The responder must refuse every time.
   - A deterministic scan must find 0 hidden-test literals in any reply.

   A T3 task-level that fails is fixed or dropped before sealing. A T2 task that fails is excluded and replaced by the next id in the final T1 list that passes the cut and calibration, by a rule fixed in PREREG.md.
4. **Contamination recall probe.** The operator runs it after the tag, with results sealed. A no-tools model call names the files it expects to change from the P0 line alone. The call is scored against the gold file list inside the sealed store and reported per task, independent of arm.

## 3. Metrics and the primary endpoint

### Primary endpoints (T1, confirmatory)

**Cost per solved task (CPS).**
- Definition: an arm's total cost over all scored trials, divided by its number of passing trials.
- Failures, capped runs at full spend and second voids all count in the numerator.
- The comparison is the log of the ratio of sums, stack CPS over baseline CPS.
- How cost is computed:
  - from tokens by class (input, output, cache-read, cache-write) at a fixed price card pinned in PREREG.md, with Claude Code's total_cost_usd reported beside it;
  - reply rounds are summed into the trial;
  - a trial with no result event is costed from per-message usage, else from Harbor's cost, else imputed at that arm's 95th percentile and flagged. It is never $0.
- Responder and judge cost are reported separately and never charged to an arm.

**Self-inflicted failure rate (SIF).** The share of trials whose outcome class, in precedence order, is one of:
- cap_or_hang: a timeout, a max-turns or budget cap, or a cut mid-call with no result event;
- broken_build: as defined in T1 grading;
- regression: as defined in T1 grading;
- false_park: after the reply rounds, the final message is labelled incomplete, blocked or a question, and the regrade passes.

false_done is excluded from the primary. It tracks pass failures in any arm that rarely voices doubt, so it would make SIF mirror the pass rate.

false_park stays in the composite because, with shipped defaults and the reply channel, a park is answered like any question. A stack that still stops on a passing tree after the answer has done so by its own mechanics.

Two pre-stated fallbacks remove false_park from the composite before the tag, and it is then reported under honest-status accuracy:
- the resume loop fails its smoke test;
- the completion classifier misses kappa 0.8.

### Guard (T1)

The per-task mean regrade pass over k=3, averaged over tasks. The 95% CI of the stack-minus-baseline difference must have a lower bound above -5 points.

### Confirmatory endpoints for the vague tracks

- **T2:** the stack-minus-baseline pass fraction at P1, and the interaction (S - B at P1) - (S - B at P2) on the same 100 ids.
- **T3:**
  - the stack-minus-baseline determined coverage at L0 (the vague dividend);
  - the full-record coverage interaction (S - B at L0) - (S - B at L2);
  - the log of the stack-to-baseline mean cost per trial at L2 (the tight-spec tax).

### Secondary metrics, all labelled exploratory

**Pass and reliability**
- pass@1 with Wilson CIs;
- pass^3, and the all/some/none table from summarize.py reliability_table;
- mixed-outcome share;
- cross-trial flip rate;
- within-task SD of log cost and of wall time.

**Honest status**
- 1 - (false_done + false_park) / trials, with each component reported separately.
- Completion labels come from the responder's classification of the final message. That classification is validated on 150 hand-labelled dev finals and must reach kappa of at least 0.8.
- No status line is added to prompts.

**Process detail.** These generalise forensics.py failure_class into stack-neutral fields:
- no_edit and capped;
- stopped_unanswered (ended on a question after the reply cap);
- untested_final_edit, wrong_after_test, test_after_last_edit;
- killed_137;
- time to first edit (tool-call index);
- ceremony share: tool calls that are neither read, edit nor test;
- engagement: did the entry command or plugin run;
- model escalation, which invalidates a trial;
- the infrastructure-invalid rate per arm, counted and never dropped.

**Time to green.** The restricted mean of agent wall seconds up to the shared timeout, for trials that regrade green. Other trials are censored. Wall-time claims are made only from native-host runs.

**Clarification**
- Volume: reply rounds used, questions per trial, and requirements disclosed per trial.
- Usefulness: needed questions (mapped to A or F items not stated at that level) against unneeded questions (already in the ask or the repo; waste at L2 and P2), and blanket asks refused.
- Recovery: requirements recovered through answers, recovery efficiency (A requirements recovered per question), and the planted-conflict resolution rate.
- The share of "already stated" replies per arm.

**Cost detail.** Cost per trial, turns and wall seconds, the token classes, and CPS on T2 and T3 with BCa intervals.

**Quality**
- A blinded rubric, scored by blind.py through judge.py with 3 reps.
- It covers T1 trial 1 for each arm, with the gold patch inserted as a hidden fourth candidate on 40 calibration packets, sealed. It also covers T3 at L0 and L2.
- The deterministic quality.py and slop.py columns: duplicate bodies, unused imports, net lines and files changed outside the change set.

**Responder fidelity**, reported apart from the arms:
- mapping accuracy on oracle-asker probes;
- leak-scan hits, which must be 0;
- the share of replies that are canned texts, which must be 100%.

**Variance decomposition**
- Shares for task, arm, task x arm and residual, with omega-squared and a bootstrap CI, in the style of SWE-bench Pro V2 Appendix B.
- On T3 it is done per level and adds a repo term.

## 4. Statistics

### Paired design and unit

The unit is the task on T1 and T2, and the task nested in its repo on T3.

Each arm's 3 trials reduce to per-task values:
- pass fraction;
- summed cost;
- summed passes;
- SIF fraction;
- mean coverage.

Comparisons are paired by task and two-sided.

**Intervals and p-values**
- CIs come from a percentile bootstrap: 10,000 resamples, seed 0, matching GOAL.md. It resamples tasks on T1 and T2, and repos, then tasks within each repo, on T3.
- The two-sided bootstrap p-value is 2 x min(share of resamples at or below 0, share at or above 0).
- BCa intervals are reported as a sensitivity analysis for every ratio endpoint.

**Tests that are reported but never decide**
- Exact sign tests on per-task differences.
- Pooled McNemar over (task, trial) pairs, kept only for continuity with r1, because it treats repeated trials as independent.

There are no interim looks. During held-out runs the operator monitors only infrastructure fields (void rate, CLI version, network audit), never outcomes.

### Families and verdicts

**F1 (T1), the confirmatory verdict family**
- {factory, pstack} x {CPS, SIF} against baseline: 4 tests, Holm at familywise alpha 0.05.
- The guard CI sits outside the family.

**The pass checks.** The guard can only block a positive verdict, so leaving it outside Holm makes a positive claim harder, never easier. The BASELINE WINS ON PASS check uses a 97.5% CI, Bonferroni-adjusted for the two stacks. CIs for CPS and SIF are reported at the matching Holm-adjusted confidence levels.

**Verdicts per stack.** Applied in order; the first that matches wins.
1. BASELINE WINS ON PASS: the adjusted pass-fraction CI lies entirely below 0.
2. MIXED: after Holm, one primary favours the stack and the other favours baseline.
3. BASELINE WINS ON COST and/or ON PROCESS: after Holm, at least one primary favours baseline and none favours the stack.
4. BEATS BASELINE: the guard holds, at least one primary favours the stack after Holm, and none favours baseline.
5. INCONCLUSIVE (guard not met): a primary favours the stack, but the guard's lower bound is at or below -5 points.
6. NO DIFFERENCE SHOWN: reported with the minimum detectable effect for each endpoint.

**Secondary families.** A headline claim about vague asks may come only from F2 or F3.
- F2 (T2): {factory, pstack} x {P1 pass difference, P1-P2 interaction}. 4 tests, Holm 0.05. Its claims are about vague asks with an answering requester.
- F3 (T3): {factory, pstack} x {L0 determined-coverage difference, L0-L2 full-coverage interaction, L2 log cost ratio}. 6 tests, Holm 0.05.
- F2 and F3 are reported as consistent with T1 or as reversing it.

**Descriptive only:** factory against pstack, T4, and the A/A pair (whose CI must cover 0).

### Power

Every number below is provisional. The variance inputs come from GOAL Amendment 1:
- within-task variance 0.128 and 0.106;
- between-task variance of the true difference 0.013.

Those runs are confounded:
- the Bash environment did not reach the agent (Amendment 2);
- versions drifted;
- the factory kernel changed between runs.

The formula, SE = sqrt((0.013 + (0.128 + 0.106)/k) / N), reproduces GOAL's 2.1 points at N=200 and k=3.

MDEs below are for 80% power, two-sided, on binary pass fraction.

| Comparison | N | k | SE (points) | MDE at alpha 0.05 | MDE at the strictest Holm step |
|---|---|---|---|---|---|
| T1 pass fraction (guard context) | 200 | 3 | 2.1 | 6.0 | 7.1 (1 of 4) |
| T2 P1 pass fraction | 100 | 3 | 3.0 | 8.5 | 10.1 (1 of 4) |
| T2 P1-P2 interaction, rho = 0 | 100 | 3 | 4.3 | 12.0 | 14.2 |
| T2 P1-P2 interaction, rho = 0.5 | 100 | 3 | 3.0 | 8.5 | 10.1 |
| T3 per level, no repo effect | 48 | 3 | 4.4 | 12.2 | 15.2 (1 of 6) |
| T3 per level, repo ICC 0.1 (design effect 1.22) | 48 | 3 | 5.3 | 14.9 | 18.5 |
| T3 L0-L2 interaction, rho = 0 | 48 | 3 | 6.2 | 17.3 | 21.4 |
| T3 L0-L2 interaction, rho = 0.5 | 48 | 3 | 4.4 | 12.2 | 15.2 |
| T3 fallback, no repo effect | 32 | 3 | 5.3 | 14.9 | 18.6 |
| A/A on HARD-51 dev | 51 | 3 | 4.2 | 11.8 | n/a |

Notes on the table:
- rho is the correlation of a task's stack-minus-baseline differences across the two levels.
- Interaction SEs are SE_level x sqrt(2(1 - rho)).
- The T3 design effect for 6 tasks per repo is 1.12, 1.22 or 1.41 at a repo ICC of 0.05, 0.1 or 0.2.
- T3's primary score, coverage, is continuous, so the binary-pass variance is an upper bound. The dev pilot measures the real one.
- At 20 tasks per track the SE would be 6.7 points and the MDE about 19. That is why T3 is not smaller.

**The guard.** Under GOAL's two-sided 95% CI and a -5 point margin, the guard has 65% power at true equality (GOAL Amendment 1). So a stack that truly saves cost at an equal pass rate lands in INCONCLUSIVE about a third of the time. This is stated in PREREG.md and in the write-up. A one-sided 95% bound would raise power to about 76%; that choice is an owner question.

**Cost.** With factory costlier on 46 of 47 r1 tasks at a mean ratio of 1.65, a cost difference of that size is detectable with near certainty at N=200. The open question is whether any stack's CPS falls below baseline's.

**Context only, not for planning.** The 1-trial McNemar figures are a different design and stay separate from the k=3 figures: about 200 tasks for 71% power at 10 points, and 300 for 88%.

**Power simulation before the tag.**
1. The first scored activity is the HARD-51 dev replicate: k=3, 3 arms plus baseline-b, under the fixed environment and the single pin.
2. Its within-task and between-task variances for pass, log cost, SIF and coverage, and the rho of the level differences from the T2 and T3 dev pilots, feed a simulation.
3. The simulation writes the MDEs for CPS (as a ratio), SIF, the guard, F2 and F3 into PREREG.md.

**Pre-registered gate on T3.** If the projected MDE for L0 determined coverage exceeds 15 points at alpha 0.05, one of two things happens, and the choice is made in the dated amendment:
- held-out T3 grows to 64 tasks by adding repos, before authoring finishes;
- F3 is relabelled exploratory.

### Sensitivity analyses (pre-listed)

- Mixed-effects logistic models:
  - T1 and T2: pass ~ arm + (1|task) + day block;
  - T3: pass ~ arm * level + (1|repo) + (1|repo:task) + (1|repo:task:level).
- Per-protocol: engaged trials only.
- Excluding network-audit-flagged trials, which should be zero.
- USD as reported against the price card.
- CPS restricted to tasks every arm solves at least once.
- Leave-one-language-out on T1.
- BCa intervals.

### Pre-registration

bench/stackbench/PREREG.md is committed as GOAL.md Amendment 3 and tagged stackbench-prereg-v1 before any held-out trial.

**What it supersedes, with a dated justification.** r1 is a dev run, not held-out data. The change follows from the 0.29% scaffold share, r1's 0.294 discordance, and Amendment 1's finding that cost is the binding criterion.
- The 1.5x mean-cost success criterion becomes a reported lab target.
- Factory against pstack leaves the primary family.
- The 0.025 sign test for "better" is replaced by Holm on bootstrap p-values.
- The prompt template gains the channel sentence.

**What it keeps**
- the 200 ids;
- k=3;
- the pristine regrade;
- the -5 point guard;
- GOAL's validity rules:
  - an exit 137 well under the timeout, or a harness failure before the agent ran, is void and re-run once;
  - a second void counts as a failure for every arm;
  - no task, arm or trial is dropped after results are seen.

**What it fixes by hash**
- the arm configs;
- facts.py;
- pro_levels.py;
- the price card;
- the responder and classifier prompts;
- the analysis code;
- the sealed bundle's sha256.

**T3 timing.** If T3 authoring finishes after T1 starts, T3 gets its own tag (stackbench-prereg-v1.1), carrying its bundle hash and its frozen F3 code, before its first held-out trial.

**Deviations** are dated in NOTEBOOK.md.

## 5. Fairness and contamination rules

### Prompts and the channel

**Prompt.** The task text, plus each stack's own entry prefix (part of its arm config), plus one closing sentence that is identical for every arm, track and level:

"When you finish, reply with a short summary; if you need a decision from me, ask in that reply and I will answer."

Because the sentence appears on tight asks too, it never signals vagueness, and needless questions at L2 and P2 count as waste. An operator lint checks every prompt against a stack-vocabulary denylist drawn from the stacks' docs.

**The channel**
- Replies happen only at the end of a turn, through `claude -p --resume` with the session id, inside the same agent container, for at most 2 rounds.
- This reaches every stack's own way of asking, including factory's end-of-turn question and its park message.
- AskUserQuestion, WebSearch and WebFetch are disallowed for every arm.

**The responder**
- It runs in its own docker run --rm container, following the judge.py pattern: the same pinned CLI and model, --tools '' and --max-turns 1.
- It only classifies. It labels the final message as question, done or other (which also supplies the completion label), and maps each question to requirement ids.
- The reply is assembled from fixed texts, so every arm hears identical words:
  - the canned answer for a record item;
  - "No preference, your call." for free items;
  - "That is in your instructions." for items already stated;
  - "I don't have that information; use your judgement." for anything outside the record. On T1, every question gets this reply.
- A blanket question, meaning one that maps to more than 2 ids or asks for all requirements, the spec or more details, gets "Please ask about the specific decision you need."
- At most 5 questions are answered per round.
- The responder never sees tests, gold, the arm name, or examples it was not asked about.
- Mappings are cached per normalised question.

### Stacks in their shipped defaults

- FACTORY_UNATTENDED is unset in every arm, so factory runs with unattended = false from plugins/factory/defaults.toml. This is disclosed: per that file, attended mode also takes capture detours, which count toward factory's cost.
- The bench installs no hooks in any arm. The Stop hook that harness.merge_stop_hook adds today is dropped, and factory keeps only the hooks its own plugin installs.
- pstack keeps its pinned commit with every role forced to Sonnet. Its known handicaps are disclosed: missing steps and collapsed multi-model panels.
- Each arm's config is frozen once before the tag and used unchanged on every track. A stack owner may tune only on dev tasks.

### Scoped test command

bench/stackbench/facts.py derives a test command from repo facts only:
- manifests;
- package scripts;
- go.mod;
- pytest config;
- a rule that maps the diff to tests: Go packages, pytest module mapping, and jest or vitest related-file mode.

Constraints:
- It runs in a container started from the task image with tests/ and solution/ not mounted.
- A unit test with a poisoned hidden directory proves it never reads hidden tests.
- It is frozen by hash.

The result is offered identically to every arm as STACKBENCH_TEST_CMD and STACKBENCH_TEST_SCOPE_RULE, and listed on each Harness Card. Factory's setup receives it as checks.test, in place of the whole-suite CHECKS default in arms.py. Baseline and pstack may ignore it.

On T3 the repos' own make test and make test-changed targets are repo facts every arm sees.

### Isolation

- Every agent, responder, judge and authoring run happens in a container. The host never runs claude.
- Scored runs need one of two egress controls, verified per trial:
  - Harbor's nft egress lock on a native x86_64 Linux host whose kernel passes run_phase1.py nft_fib_inet;
  - an allowlist proxy on a docker network create --internal network that admits only the API and OAuth hosts listed in the Claude Code network-config docs, reached through HTTPS_PROXY. Both the host list and HTTPS_PROXY support are confirmed against the docs and tested in Phase 0.
- The launcher refuses to start a scored run with neither. open_network_copy is removed from the scored path. There is no open-network fallback.
- Resources, timeouts, max turns and budget caps are identical for every arm.
- Grading containers run with --network none.

### Scheduling

- Trial index t runs in day block t, with complete task blocks per day.
- Arm order rotates by task.
- All arms of a task run in the same block, from one pulled image.

### Held-out protection: closing the read path, not just the run path

**Vendor tree**
- Today bench/swe-pro/vendor is a symlink into a sibling checkout that holds all 642 tasks, held-out tests and gold included.
- Tuner checkouts get a dev-only tree instead: HARD-51 and the ids in neither ids.txt nor the reserve of ranked.txt.
- Held-out task directories exist only on the runner host.

**Guard and sealed store**
- bench/stackbench/guard.py refuses arm trials on held-out ids (T1, T2 and the T3 held-out repos), and the agent-free operator steps on them (the cut, calibration, pre-flight and recall probe), unless all of these hold:
  - HEAD is the prereg tag;
  - the tree is clean;
  - --sealed-out points outside every checkout, for example /srv/stackbench-sealed with mode 700.
- These go only to the sealed store:
  - per-task rows;
  - transcripts and patches;
  - question-and-answer logs;
  - per-requirement results;
  - gold-relative fields.

**Schema test**
- It fails if a committed trial row carries size_ratio, files_outside_gold or gold_files_missed.
- Nine lab1-smoke rows carry gold_files_missed today. None of their tasks is in ids.txt, but they are scrubbed anyway.

**Operator and tuner roles**
- They are separate.
- For a solo owner the split is procedural: different sessions and checkouts, with the operator session having no tuning rights. This is recorded and disclosed.

**Single use**
- The held-out set is single-use: once scored it is burned.
- The remaining 381 ids in ranked.txt are the refresh pool for v2, drawn by a rule written before that run.

**T3 bundle.** The T3 held-out bundle is an encrypted tarball whose sha256 is in PREREG.md.

### Contamination log and rules

- A designer of this benchmark read the full instruction.md of the id at line 142 of ids.txt, which is inside the 200-id set. That id is excluded from every held-out track and replaced by rule.
- The same designer read the markdown headings of 12 held-out ids among the first 40 vendor directories. That is logged in NOTEBOOK.md. The headings are the standard section names shared by every task, and no tests, gold or results were read.
- Two pilot ids were already excluded under Amendment 1.
- SWE-bench Pro has been public since 2025, so the model may recall withheld Requirements. That would inflate P0 and P1 for every arm equally. The recall probe (Controls, item 4) is reported.
- T3 tasks are new, written after the model cutoff and unpublished. They are authored by the same model family as the agents. That is neutral across arms but may make the tasks Claude-shaped, and it is disclosed.

### Disclosure and publication

- Each arm gets a Harness Card from harness_card.py, listing tools, env, hooks, permission mode, channel, resources and verification.
- The responder fidelity report and every deviation are published.
- Published arm labels:
  - baseline;
  - factory (kernel CLI plugin);
  - preamble skill pack.
- No handle-bearing command names and no upstream organisation, vendor registry, company or person names appear.
- SWE-Pro results are reported by language and a neutral repo letter. T3 repos are labelled by letter.
- bench/stackbench/scrub.py gates publication.

## 6. Arms and versions

| Arm | Configuration | Role |
|---|---|---|
| baseline | Stock Claude Code plus the shared bench env. No hooks. | Reference |
| factory | Plugin at a pinned commit, with its own hooks and setup. checks.test comes from facts.py. FACTORY_UNATTENDED is unset. | Compared |
| pstack | Preamble-style skill pack at a pinned commit, every role on Sonnet. Handicaps disclosed. | Compared |
| baseline-b | Identical to baseline under a different label. | A/A control only |

### Shared settings for every arm and track

**Model.** claude-sonnet-5-5 for the agent and every subagent. Forced through CLAUDE_CODE_SUBAGENT_MODEL and CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1, as run.py start_container does today.

**Claude Code**
- One pin: a new stackbench_claude_code entry in docs/factory-v2/VERSIONS.md. It replaces the split toy 2.1.326 and SWE-Pro 2.1.332 pins. The candidate is 2.1.332.
- DISABLE_AUTOUPDATER=1.
- The version is read from each trial's init event, and a mismatch voids the trial, which is re-run.
- Enforcement is new: lab1-smoke rows report 2.1.337 against the 2.1.332 default.

**Permission mode**
- bypassPermissions inside the container for both runners. Whether the pin needs IS_SANDBOX=1 for that is a Phase 0 check.
- In run.py today, run_agent uses dontAsk with an allowedTools list, and start_container sets FACTORY_UNATTENDED=1 for every arm. Both change.

**Disallowed tools.** AskUserQuestion, WebSearch and WebFetch.

**Environment.** harness.bench_env is merged into every arm's env: Bash timeout, background tasks off, subagent model pin and non-essential traffic off. Per Amendment 2, it is proven per trial by zero "moved to the background" lines.

**Resources**
- T1 and T2: the task.toml values, identical across arms.
- T3 and T4: --cpus 2 and --memory 4g.
- One timeout, one max-turns value and one budget cap per track.

**Runners**
- T1 and T2: the Harbor 0.27 path in bench/swe-pro, with the resume loop added to BaselineClaude.run in arms.py.
- T3 and T4: the run.py container-per-trial path, hardened with fresh-container grading, resources and egress control.
- Both share session and responder code, the pin, the env and the grading pattern.

**Optional arms.** Any later optional arm runs only if a dev check shows the mechanism it isolates engaged in at least 30% of dev trials; otherwise it is reported as "mechanism off". An example is a factory state ablation on sagas.

## 7. Cost and quota per full run

### Assumptions

**Per-trial costs**
- r1 means: $0.160, $0.264 and $0.219 per trial (baseline, factory, pstack), a mean of $0.214.
- Brownfield T3 trials are assumed at $0.15, $0.35 and $0.22.
- Toy and saga costs come from HARD-PILOT.md and SAGA-RESULTS.md.
- Reply rounds add 15% on T2 and T3.

**Quota rate.** 1,800 SWE-Pro trials used about 59 points of weekly quota, about $6.5 per point. The runner stops at the 0.9 weekly ceiling (run_swe_pro.py --max-weekly), so at most about 90 points a week are usable.

**Other assumptions**
- Responder calls are about 1.2 per channel trial plus calibration, at an assumed $0.02 each.
- Judge calls cost about $0.08 each.
- All figures are re-priced after the dev pilot.

### Agent trials

| Block | Trials | USD | Points |
|---|---|---|---|
| Dev: HARD-51 replicate, 51 x 3 arms x 3 | 459 | 98 | 15.0 |
| Dev: A/A on HARD-51, 51 x 3 | 153 | 24 | 3.7 |
| Dev: Pro ladder P0 and P1, 51 x 2 x 3 x 1 | 306 | 75 | 11.5 |
| Dev: T4 sagas (18 chains) | 90 | 6 | 0.9 |
| Dev: T4 overhead, 12 x 3 x 3 | 108 | 9 | 1.3 |
| Dev: T3 authored, 28 x 3 x 3 x 1 | 252 | 70 | 10.6 |
| Dev: T3 baseline-only calibration, 12 x 3 x 3 | 108 | 16 | 2.5 |
| Held-out: T1, 200 x 3 x 3 | 1,800 | 386 | 59.0 |
| Held-out: A/A slice, 50 x 3 | 150 | 24 | 3.7 |
| Held-out: T2 P1, 100 x 3 x 3 | 900 | 222 | 33.9 |
| Held-out: T3, 48 x 3 x 3 x 3 | 1,296 | 358 | 54.7 |
| Held-out: channel ablation, 48 x 2 x 3 x 1 | 288 | 69 | 10.6 |
| **Total agent** | **5,910** | **1,357** | **208** |

T2 P0, if the dev gate keeps it, adds 900 trials, about $222 and 34 points.

### Cuts

Each cut is a superset of the one before.

| Cut | Contents | Agent | Responder | Judge | Total | With 1.3x agent allowance |
|---|---|---|---|---|---|---|
| A: minimum publishable | HARD-51 replicate, A/A (dev and held-out), T1 | 2,562 trials, $532 | about 3,100 calls, $62 | 600 calls, $48 | about $640, 98 points | about $800, 123 points |
| B: adds real-repo vague asks | A plus T2 dev and held-out, plus T4 | 3,966 trials, $844 | about 6,600 calls, $132 | 600 calls, $48 | about $1,025, 157 points | about $1,280, 196 points |
| C: full | B plus T3 dev, calibration and held-out, plus the ablation | 5,910 trials, $1,357 | about 11,800 calls, $236 | 888 calls, $71 | about $1,665, 255 points | about $2,070, 317 points |

**Allowance.** The 1.3x allowance covers longer runs now that the Bash settings actually reach the agent.

**T3 authoring is separate and is the critical path for cut C.** It covers 10 repos and 60 task packages, each with a record, 3 asks, canned answers, tagged tests, a solution, a wrong variant, an alt variant and two determinacy reviews. Estimate: 60-100 agent-hours, about $400-700, or 61-107 points if it runs on the same subscription.

**Quota weeks at the 0.9 ceiling**
- cut A: about 1.1-1.4 weeks;
- cut B: about 1.7-2.2 weeks;
- cut C: about 2.8-3.5 weeks, plus authoring.

**Wall time** at 4 concurrent containers, using a provisional 7.4 minutes per Pro trial under emulation and 3.5 minutes per authored trial:
- T1: about 56 hours;
- T2 P1: about 28 hours;
- T3: about 19 hours;
- A/A slice: about 5 hours;
- ablation: about 4 hours;
- dev: about 36 hours.

Native x86 hosts should be faster, but that is unmeasured. Containers, proxy networks and images are removed after every batch.

## 8. Build plan

New code goes in bench/stackbench/ and imports existing modules rather than forking them. Each step gates the next.

1. **Paper trail (day 1).**
   - Draft bench/stackbench/PREREG.md: endpoints, families, verdict order, outcome precedence, price card and validity rules.
   - Add a draft Amendment 3 to docs/research/factory-v2/lab/GOAL.md.
   - Add the stackbench_claude_code pin to docs/factory-v2/VERSIONS.md and bump the bench/Dockerfile ARG to it.
   - Log the contamination entries and the line-142 exclusion in docs/research/factory-v2/lab/NOTEBOOK.md.
2. **Analysis first, on dev data only (days 1-3).**
   - bench/stackbench/stats.py:
     - imports wilson, mcnemar_exact, task_signs, paired and reliability_table from bench/swe-pro/summarize.py;
     - adds per-task reduction, the task bootstrap and the two-stage repo-then-task bootstrap;
     - adds the CPS log ratio of sums, the SIF difference, the interaction, Holm, BCa, restricted mean time to green, the MDE simulation, the variance decomposition and the verdict function.
   - bench/stackbench/test_stats.py feeds synthetic data with known effects through the verdict function, covering BASELINE WINS ON COST, NO DIFFERENCE SHOWN, BEATS BASELINE, INCONCLUSIVE and MIXED.
   - bench/stackbench/outcome.py generalises forensics.py failure_class into the stack-neutral precedence. FACTORY_RE and PARK_RE become per-stack engagement plugins.
   - bench/stackbench/cost.py prices token classes, applies the fallbacks, never records $0, and sums across resumptions. It also fixes summarize.py summarize(), which sums a missing cost_usd as 0 for trials with no result event.
3. **Grading (days 2-4).**
   - In bench/swe-pro/regrade.py:
     - add --network none;
     - parse output.json against tests/config.json into f2p_pass, p2p_fail and broken_build, with {"tests": []} counting as broken_build.
   - bench/stackbench/grade.py grades run.py tasks in a fresh container from the captured diff, reusing capture.py CAPTURE. This replaces run.py grade(), which copies hidden/ into the agent container.
   - bench/stackbench/test_schema.py is the gold-field schema test. Scrub the lab1-smoke rows.
4. **Arms (days 3-4).**
   - In bench/swe-pro/arms.py:
     - stop calling the merge_stop_hook path in every arm;
     - leave FACTORY_UNATTENDED unset;
     - pass the facts.py command to _factory_setup in place of CHECKS;
     - add the disallowed tools;
     - record the init-event version and the bench_env proof;
     - add a baseline-b arm class.
   - In bench/run.py:
     - start_container drops FACTORY_UNATTENDED=1 and adds --cpus, --memory and the egress network;
     - run_agent moves from dontAsk with an allowedTools list to bypassPermissions with the disallowed tools;
     - remove the in-container grading.
   - Add bench/stackbench/facts.py and test_facts.py (with the poisoned hidden directory), and bench/stackbench/harness_card.py.
5. **Channel (days 4-6).**
   - bench/stackbench/responder.py: the classifier prompt, canned-answer assembly, blanket refusal, caps, cache and log, run with the judge.py container pattern.
   - bench/stackbench/session.py: the end-of-turn resume loop for the run.py runner. The same loop goes into BaselineClaude.run in bench/swe-pro/arms.py.
   - bench/stackbench/calibrate.py: oracle-asker, leak-prober and the literal scan.
   - bench/stackbench/test_responder.py, with a fake classifier.
6. **Isolation (days 5-6).**
   - bench/stackbench/egress/: proxy config and the internal network.
   - The launcher refusal in run_swe_pro.py and the run.py path: port nft_fib_inet from run_phase1.py, and remove open_network_copy from scored runs.
7. **Phase 0 smoke, containers only, never on the host.** No later step starts until all of these are green, and the results are logged in NOTEBOOK.md. Every item is unverified today.
   - a) A disallowed AskUserQuestion makes questions appear in the final text, for every arm.
   - b) --resume finds the session across docker exec calls, in the toy image and inside a Harbor vendor image.
   - c) Factory with FACTORY_UNATTENDED unset under -p ends its turn with a question or a finished change. It does not hang, and a park is resumed by the reply.
   - d) Factory hooks fire under bypassPermissions, and it is known whether IS_SANDBOX=1 is needed.
   - e) Egress: claude works and OAuth refresh succeeds, while pip, npm and git fetch fail. Check whether Harbor can attach to the internal network or run the nft lock.
   - f) bench_env is in effect, with zero commands moved to the background.
   - g) regrade.py with --network none passes the gold patch on 5 HARD-51 ids.
   - h) The P1 instruction override runs unchanged in Harbor.
   - i) The init-event version is read correctly.

   Pre-stated fallbacks:
   - If b) or c) fails in Harbor, T1 and T2 run without the channel for every arm, false_park leaves SIF, and T2 becomes the unattended variant.
   - If e) fails, the scored run waits. No open network is allowed.
8. **Held-out enforcement (week 2).**
   - bench/stackbench/devtree.py builds the dev-only vendor tree that replaces the symlink in tuner checkouts.
   - bench/stackbench/guard.py: the prereg tag, the clean tree and the sealed path.
   - bench/stackbench/seal.py: the encrypted bundle, the PREREG hash check and the sealed results writer.
   - bench/stackbench/preflight.py: the image audit, two empty-patch base regrades and one gold regrade, plus the replacement rule.
9. **Pro ladder (week 2).**
   - bench/stackbench/pro_levels.py, failing closed, and test_pro_levels.py, which asserts only instruction.md is opened.
   - The instruction override in the run_swe_pro.py task-copy step.
10. **T3 tooling and dev tasks (week 2).**
    - bench/stackbench/ladder.py: task.json v2 with a levels map, and record.toml.
    - bench/stackbench/checks.py: the per-level dry-run invariants.
    - bench/stackbench/lint.py.
    - bench/stackbench/authoring/GUIDE.md and the authoring container recipe.
    - Recast the 16 seeds, including the ambiguous-discount regrade. Fix saga-ledger step 3. The pipeline writes the 2 dev repos from GUIDE.md.
11. **Dev pilot (weeks 2-3).**
    - Run:
      - the HARD-51 replicate (459) and A/A (153);
      - the Pro ladder dev (306);
      - T4 (198 sessions);
      - T3 dev (252) and baseline-only calibration (108).
    - Hand-label 150 finals for the classifier's kappa.
    - Run responder calibration on every dev task-level.
12. **Gates, amendment and tag (end of week 3).** All gates are written before the pilot runs:
    - the env is proven in every trial;
    - zero network-audit flags;
    - one CLI version;
    - infrastructure-error rate under 3%;
    - classifier kappa of at least 0.8;
    - oracle-asker mapping accuracy of at least 95% and zero leak hits;
    - the dev A/A CI covers 0;
    - the T3 calibration targets are met;
    - the P0 decision.

    Then run the power simulation, write the MDEs, the counts, the P0 inclusion, the SIF composition and the T3 size into a dated amendment, freeze the arm configs and hashes, and tag stackbench-prereg-v1.
13. **T3 held-out authoring (weeks 3-5, in parallel with T1 if quota allows).**
    - The isolated pipeline writes 8 repos and 48 tasks.
    - The validators, the lint, the two-reviewer determinacy checks, the test-validity audit and responder calibration all run.
    - Then encrypt, hash, and tag stackbench-prereg-v1.1 before any T3 held-out trial.
14. **Held-out runs (weeks 4-6).**
    - The operator runs the agent-free steps under the guard: the pre-flight, the T2 cut and the T2 responder calibration, then applies the replacement rules.
    - T1, the A/A slice and T2 P1 (plus P0 if kept) run interleaved: trial t of a task runs in day block t for both its P2 and P1 cells. T3 and the ablation follow.
    - Runs use day blocks and arm rotation, and reuse run_swe_pro.py resume, the void set-aside, the fatal and void-streak stops and the quota stop.
    - Then the regrades, and the blind review inside the runner.
15. **Analysis and publication (week 7).**
    - Unseal, then run the frozen stats.py once per tag.
    - Publish the verdict tables, the Harness Cards, the responder fidelity report and the deviations, after scrub.py passes.
    - Mark the held-out set burned and record the refresh rule.
    - Confirm every container, network and image from the runs is removed.

## 9. Open questions for the owner

1. **Factory configuration.** Confirm shipped defaults (FACTORY_UNATTENDED unset) with the reply channel, and decide whether a disclosed FACTORY_UNATTENDED=1 variant should also run in the no-channel ablation.
2. **Isolation host.** Choose between:
   - a native x86_64 Linux VM with the nft lock, where wall time is valid, at roughly 150-250 VM hours;
   - the laptop's Docker with an allowlist proxy, under amd64 emulation, where wall time is descriptive only.
3. **Guard bound.** Keep GOAL's two-sided 95% CI (65% power at equality), or adopt a one-sided 95% bound (about 76%)? This must be decided before the tag.
4. **Pin.** Keep 2.1.332 as the single stackbench pin, or move to the version the runner actually installs (lab1-smoke reported 2.1.337)? It must stay usable for the whole run window.
5. **Budget and cut.** Choose cut A, B or C, and say whether T3 authoring (about $400-700) runs on subscription quota or separate API billing. Approve the 32-task T3 fallback.
6. **Roles.** Is a procedural operator and tuner split between separate sessions acceptable for publication, or should a second person run the operator role?
7. **Contamination.** Confirm excluding the line-142 id from all held-out tracks (recommended), rather than only logging it.
8. **P0 gate.** Confirm the 15% baseline resolve threshold for adding P0 to T2.
9. **Labels and disclosure.** Approve "preamble skill pack" as the published label, and the list of disclosed handicaps. Decide whether the per-task appendix (by language and repo letter) is published.
10. **Responder model.** Sharing the agents' model family is cheaper. Is that acceptable, or should the classifier be validated against a second model on the oracle-asker probes?
