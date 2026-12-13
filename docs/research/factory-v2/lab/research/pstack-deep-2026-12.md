# pstack in depth: what it does, why it works, what the factory should take

Date: 2026-12-12. Read-only study. Nothing in pstack was run.

**Sources and citation rules**
- `pstack/<path>:<line>` means github.com/cursor/plugins at commit 67f6abc (repository head, 2026-12-12). pstack itself last changed at aa9d1df (2026-12-03), version 0.15.51 (`pstack/plugin.json:4`).
- Paths with no prefix are relative to `docs/research/factory-v2/lab/`.
- Web claims come through a fetch tool that summarises pages. Quotes from it are marked **(via summary)**. Check them against the page before reusing them.
- The X posts returned HTTP 402 and were not read. Only search-result snippets exist for them.
- The full inventory is in `../v2.0-plan/research/pstack.md`, read at eae858f (2026-12-04, same 0.15.51). This note does not repeat it.

## 1. What pstack does, skill by skill

pstack has 36 command skills, 24 principle skills, 22 playbooks and 2 agents (`../v2.0-plan/research/pstack.md:15`). The README frames it as "if you want to go fast, go deep first" (`pstack/README.md:5`) and "fearless parallelism" (`pstack/README.md:9`). Almost every skill runs only when the user types it (`disable-model-invocation: true`, for example `pstack/skills/poteto-mode/SKILL.md:4`).

| Group | Skills | What they do |
|---|---|---|
| Router | poteto-mode, poteto-agent, worker.md | Matches the task to a playbook, copies its steps into a todo list, and names the principle behind each decision (`pstack/skills/poteto-mode/SKILL.md:15,108`). Every spawned agent reads worker.md first (`:20`). |
| Playbooks (22) | investigation, bug-fix, perf, hillclimb, runtime and trace forensics, feature, refactoring, prototype, visual-parity, authoring-a-skill, eval, babysit, shipping, autonomous-run, autopilot-full, autopilot-stack, session-pickup, pause-safely, multi-phase-plan, worktree-cleanup, opening-a-pr | Short step lists, 8 to 25 lines each (`pstack/skills/poteto-mode/playbooks/`). |
| Understand | how, why, recall, teach, ketchup, ketchup-video, bro, in-your-own-words, poteto-help | Explain code from source (how) or from the commit and PR record (why). Catch the operator up. |
| Shape the ask | sharpen, reframe, figure-it-out | sharpen rewrites a prompt deeper. reframe names the problem in expert terms (`pstack/skills/reframe/SKILL.md:7-16`). figure-it-out designs a playbook when none fits (`pstack/skills/figure-it-out/SKILL.md:9`). |
| Design | architect, arena, swarm | Settle the shape across a function boundary. Run N attempts and merge the best parts (arena). Run N workers over separate slices (swarm). |
| Review | interrogate, blast-radius, no-comments, comment-sicko | Adversaries on other models try to break a diff. A finding survives only if a run proves it (`pstack/skills/interrogate/SKILL.md:9,19,23`). |
| Verify | create- and maintain-verification-skill, create- and maintain-formal-verification-skill, statechart, benchmark-checklist, tdd | Generate a project-local skill that drives the real app. Check one property formally. Vet a measured number. Sections 2 and 5 cover them. |
| Learn | reflect, correct, no-prose, automate-me, show-me-your-work | Turn repeated corrections into checks: architecture first, then types and lint, then tests, docs last. Keep a TSV decision trail. |
| Prose | unslop, technical-writing, typescript-best-practices | Writing standards. |
| Setup | setup-pstack, make-bot-ui | Model routing per role (`pstack/skills/poteto-mode/SKILL.md:88-96`). |
| Principles (24) | core 10, architecture 6, verification 5, delegation 2, meta 1 | One rule each (`pstack/README.md:227-261`). The verification group is prove-it-works, fix-root-causes, sequence-verifiable-units, test-behavior-not-implementation and explain-the-number. |

**Recent changes, from `git log -- pstack`**

| Date | Commit | Change |
|---|---|---|
| 2026-10-12 | c49b37a | A verify skill counts the app as ready only when it is usable, not just running. |
| 2026-10-17/18 | 4382e68, 7b353f7 | Added create- and maintain-formal-verification-skill. |
| 2026-10-21/23 | eb4db2b, 00d5dec | Added statechart, which draws TLA+ models. Generated verify skills read model-check results through it. |
| 2026-10-27 | c742dd6 | Orchestrate became agentic: the orch CLI was deleted, about 3,066 script lines under `pstack/` (6,348 counting the generated harness copy). |
| 2026-11-14 | bf0c7cd | New default models. sharpen now asks for prototypes. |
| 2026-11-16 | 2f87c85 | Principle and playbook texts shortened. worker.md added. The Orchestrate playbook deleted (`git log --diff-filter=D`). Routing became Opus-first, capped at xhigh. |
| 2026-11-19 | e58dd04, dd24b67 | The panel's Gemini seat moved to Gemini 4 Neon. |
| 2026-11-23 | 2dd5c0c, 9e278fe | Added /reframe. It lists the two or three problems a vague description could be. |
| 2026-11-28 | 4d5593e | statechart compiles Lean 4 proofs. |
| 2026-12-03 | aa9d1df | Added /no-prose. The eval playbook gained preregistration, paired and negative controls, ablation and k≥2 trials (`pstack/skills/poteto-mode/playbooks/eval.md:17,20`). Version 0.15.51. |

There has been no pstack commit since 2026-12-03, and there is no GitHub release (`gh release list` is empty). Open, unmerged pstack PRs whose authors are not the pstack author (from a `gh pr list` capped at 10 results):
- #1501, "confirm goals and decisions": in-your-own-words would wait for confirmation;
- #1503: delegated owners would send ambiguous review findings to the operator;
- #1336: resumable verified plans that map acceptance criteria to evidence;
- #1468: a Copilot adapter;
- #1505: a warning about skill names colliding.

The bodies of #1501 and #1503 say no live model run was done, and their checks are structural only.

## 2. Why it works: the mechanism behind trusting agent verification

The claim is that verification is the step that waits on a human. Make the agent able to do it and the human stops being the bottleneck (`pstack/docs/guide/06-verify-and-ship.md:5`). In the talk she says code review "has now really shrunk into looking at verification artifacts" (https://ai.engineer/code/2026/talks/lauren-tan, **via summary**). The mechanism has six parts.

1. **Real-artifact evidence.** Proxies do not count: "it compiles", self-reports, cached output (`pstack/skills/principle-prove-it-works/SKILL.md:9`). Script the check so it can be rerun (`:11`). Done is stated up front as checks (`06-verify-and-ship.md:9-17`), and the reply carries the commands and their outputs.
2. **The author never judges its own work.** "Only a verdict from an agent that did not write the code counts". Green CI and bot approval are not verdicts (`pstack/skills/poteto-mode/playbooks/shipping.md:5`). The feature playbook makes delegation mandatory because "the gain is review separation, not lines saved" (`playbooks/feature.md:12`).
3. **A finding counts only if a run proves it.** Adversaries report a command, its output and the output the intent needs. Anything not run is left out (`pstack/skills/interrogate/SKILL.md:19`). Each finding is rerun before it is kept (`:23`). This cuts false alarms at the source.
4. **A check that was never seen failing proves nothing.** Formal checks are shown failing on a broken variant (`06-verify-and-ship.md:112`). The handoff proof runs the generated skill on a scratch change that breaks the property (`:114`).
5. **A verdict covers one patch.** It is keyed by `git patch-id`, so a rebase keeps the verdict only if the patch is unchanged (`playbooks/shipping.md:7`). Code merges only as part of the contiguous verified run from the bottom of the stack (`:6`).
6. **Trust is earned before autonomy.** Make a loop autonomous only after four things hold (`pstack/docs/guide/07-overnight.md:9-16`):
   - you have done the task once;
   - the agent has your tools;
   - every stage can stop the line;
   - repeated failures have been turned into checks.

   The talk says an automated trigger comes "only once the agent can write good code, verify it and act on the issues it finds" (https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine, **via summary**).

**How it decides to stop, check, ask, or keep going**

| Decision | Rule | Source |
|---|---|---|
| Keep going | The work is reversible: code, notes, splitting tasks, team chat, evals. "Proceed, then present." | `pstack/skills/principle-never-block-on-the-human/SKILL.md:9-14`; `poteto-mode/SKILL.md:76` |
| Run it instead of asking | A fork that a run can settle is settled by a prototype. | `poteto-mode/SKILL.md:21`; `playbooks/multi-phase-plan.md:6` |
| Ask the human | Only for irreversible actions (force-push to a shared branch, deploy, data deletion, messages outside the run), or for a product or preference call that no experiment can settle. Delegated workers "never call a tool that shows a person a question". | `poteto-mode/SKILL.md:78`; `worker.md:7`; `playbooks/autonomous-run.md:9` |
| Check | After each unit, against the predicate, before the next unit. Verification always runs on the cheaper swarm-worker model. | `playbooks/autonomous-run.md:7-8`; `poteto-mode/SKILL.md:96` |
| Block | Only for a failing run at this head or a bug a user would hit. A problem the base already has gets one line and does not block. | `worker.md:6`; `playbooks/autopilot-full.md:16` |
| Stop | When the predicate holds. A plateau means pivot, not stop. Stop at a real dead end and write up why. Never relax the predicate. A duration is not a finish condition. | `playbooks/autonomous-run.md:11`; `07-overnight.md:36,120` |
| Escalate the model | Fable runs only when named, or after two failed Opus runs of the same brief. | `poteto-mode/SKILL.md:94` |
| Do not over-check | "The bar in your kickoff is the whole bar. Add no check, gate, sign-off or review round above it." | `worker.md:4-5` |
| Watch for stalls | A /loop audit judges each agent by its side effects. An agent is stuck after its stuck-after runtime, and gets replaced at once. | `playbooks/autopilot-full.md:22` |

**What create-verification-skill does, step by step** (`pstack/skills/create-verification-skill/SKILL.md`)

1. **Interview the repo, not the user** (`:11-19`). Five questions:
   - Surface: what does a user touch?
   - Run: how does it start, with which ports, env, seed data and auth?
   - Drive: use an existing harness first, then CDP, a PTY or tmux, or HTTP.
   - Observe: what evidence can be captured?
   - Isolate: can two instances run side by side?

   Ask the user only what the code cannot answer.
2. **Fix a broken base first** (`:21`). If the checkout does not build or start, fix it or report it precisely. A skill written against a broken base "teaches wrong steps". It may add marked scaffolding and must remove it in cleanup.
3. **Generate `verify-<app>/SKILL.md`** with six sections (`:25-32`):
   - **Launch:** from an empty data directory to a usable state, not just a process that answers.
   - **Doctor:** one read-only check of whether this instance is worth driving.
   - **Drive:** real selectors and commands from this repo.
   - **Evidence:** the real user path, the action and the resulting state, side effects too, and mocks only at production boundaries.
   - **Cleanup:** kill only what you started, and keep the evidence.
   - **Helpers:** scripts must be executable and their use shown.
4. **Seed a feature map** (`:36`). Write 3 to 5 feature files, each with four headings. A journey whose precondition fails reports the failure and is never weakened to pass. Driving one convenient entry point is incomplete when the map lists others.
5. **Prove it once** (`:40`). Launch, doctor, drive one feature, capture evidence and clean up. Then confirm the evidence survived cleanup. "A generated skill that was never executed is a draft, not a deliverable." List each step a stand-in environment did that the real target will not.
6. **Offer maintenance** (`:44`). maintain-verification-skill has three outcomes: clean, changed or blocked. It edits only the verify skill's own directory and never product code (`pstack/skills/maintain-verification-skill/SKILL.md:15-21`). It runs one read-only source reader per feature, then a live pass under three invariants (`:29,33`). The guide says to run it daily (`06-verify-and-ship.md:88`), but nothing schedules it.

**Caveats on "why it works"**
- **Unproven: the whole mechanism is prose.** pstack has no hooks. The only code is a logger, a read-only PR watcher, an audit script and statechart (`../v2.0-plan/research/pstack.md:18`).
- In our r1 arm, pstack loaded in 51 of 51 trials and never read a playbook, spawned a subagent or read a principle leaf (`NOTEBOOK.md:100-104`). The lab has not yet tested the mechanism described above.
- The verify step that bounds trust sits in a skill the user has to type.
- In the H19 smoke run, Bash was denied in every arm. pstack still claimed 10 features done from reading the code, and 1 of those claims was false. The factory claimed none (`experiments/trusted-throughput/SMOKE-RESULTS.md:15-29,51`). Prove-it-works as prose did not stop a claim nobody had checked.
- Where the lab did measure pstack, its strength was how it asked. On H21 it had 24 of 24 questions hit a real gap and asked 0 questions where everything was stated. It passed 40 of 54 at $0.146 per pass. The factory passed 33 of 54 at $0.293 per pass (`experiments/asking/RESULTS.md:14,54`). No difference reached p < 0.05 (`:18`).

## 3. Public claims about shipping volume

Every figure is the author's own report. None has an inspectable PR list, defect rate or cost.

| Date | Claim | Who, where | Evidence | Status |
|---|---|---|---|---|
| 2026-08 (approx.) | "shipped 1000 PRs last month and am on track to doubling that" | Lauren Tan, https://x.com/poteto/status/2090141955695198633 | Search snippet only. Fetch returned 402. The date is from search, not the post. | Unverifiable. Not read. |
| 2026-08-12 | "3000+ PRs in 5 months" (workshop slide) | Reported by https://wkndagency.com/resources/ai-agent-verification/ (search snippet only, not fetched) | Secondary source | Unverifiable |
| 2026-08-31 | About 2,000 PRs a month | "Complete Guide to pstack Pt. 1", https://x.com/poteto/article/2094457600259842065, per https://postgrok.com/entities/lauren-tan (**via summary**) | Not read (402) | Unverifiable |
| 2026-09-21 | "here's how i shipped 2,500 PRs last month to production" | Tan, X post and video, quoted by https://folkfox.com/pstack-2500-ai-agent-prs-verification/ and https://www.selfaligned.me/newsletter/how-poteto-ships-2500-prs/ (**via summary**) | The screenshot shows a view count, not a PR count. The Compile London listing says 2,000. | Self-reported. The two figures conflict. |
| 2026-11-11 | "I shipped 3,000 PRs to prod last month". A chart shows March 68 to October 3,127, totalling 10,732. | Tan, AI Engineer CODE talk "All Code Is Slop (Except Mine)" (https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine, **via summary**) | Chart only. No data source. | Self-reported |
| 2026-11-11 | Team: "11,000 pull requests to production" last month. The slide says the team merged 10,926 in October. 227 contributors. Revert rate "about half a percent". | Same talk, also at https://ai.engineer/code/2026/talks/lauren-tan. Two page summaries disagree on 11,000 versus 10,926, and on whether 10,732 is her own total. | Chart only | Self-reported and internally inconsistent. Not reconciled here. |

**What can be checked.** GitHub search finds 10 public PRs by `poteto` created in August 2026, and 9 merged public PRs created in November 2026 (`gh api search/issues`, run 2026-12-12). The claimed volume is therefore in private repositories and cannot be checked from outside.

**What the volume rests on.** The talk credits cloud agents that run while she sleeps, and merges the agents make themselves (**via summary**). The playbooks match this: autopilot-full merges "only what you verified" (`playbooks/autopilot-full.md:17`). Sources disagree on her employer. This note leaves it out.

## 4. What pstack does NOT do

| Capability | pstack today | Source |
|---|---|---|
| Build from a vague idea | Partial. /reframe rewrites a description in expert terms and picks the likeliest problem, but only when typed, and it writes no spec or criteria. in-your-own-words restates the goal. Confirming it is an unmerged PR (#1501). | `pstack/skills/reframe/SKILL.md:9-14` |
| Specs | Absent, by choice: "i don't believe in planning. the best spec is code." multi-phase-plan writes a PR checklist and stops before the code. PR #1336 (acceptance criteria to evidence) is unmerged. | `pstack/README.md:271-273`; `playbooks/multi-phase-plan.md:3,9` |
| Locked intent or criteria | Absent. The predicate lives in the prompt. "Never relax the predicate" is prose, and nothing checks drift against a stored spec. | `playbooks/autonomous-run.md:5,11` |
| Parallel lanes | Present: swarm, arena, autopilot-full (one owner per PR, run off trunk, not stacked), and the throughput checkpoint for blocking steps, workstreams and shared state. Lanes are planned per task by prose. There is no persisted partition. | `playbooks/feature.md:7-11`; `playbooks/autopilot-full.md:13` |
| Feature map | Present, as a verification map of user journeys (3 to 5 to start). It is not used to split build work or to check that untouched features still work. | `create-verification-skill/SKILL.md:36` |
| Deployment | Absent. A deploy is one of the four actions where pstack always stops (`poteto-mode/SKILL.md:78`; `worker.md:7`). The pipeline ends at merged. | |
| Enforcement | Absent. There are no hooks or kernel, and a verdict is a PR comment that nothing parses. | `../v2.0-plan/research/pstack.md:334` |
| Run without a typed skill | Weak. Almost every skill runs only when typed, so a bare session gets none of it. | `../v2.0-plan/research/pstack.md:15` |

## 5. What the factory should adopt, each with its test

Each item below lists:
- the pstack source it comes from;
- the lab evidence that already bears on it;
- the change to the factory;
- the experiment, with a prediction and a kill criterion.

Tier 0 means a replay with no model (`FAST-LOOP.md:37-61`). Counter-evidence for all of them: a "verification ritual" added about 23% cost with no accuracy gain (`FAST-LOOP.md:20-23`). So an item must improve judge agreement or cost per solved task. More checking alone does not count.

**A1. Ask by pstack's reversibility rule.**
- **Source:** `worker.md:4-7`; `never-block-on-the-human/SKILL.md:9-15`; `poteto-mode/SKILL.md:21`.
- **Lab evidence:** already measured, and it favours pstack. The factory's H21 rule was falsified: ask precision 13 of 27, 17 questions at L2, 30 of 54 trials stalled on its own example rules (`experiments/asking/RESULTS.md:8-15,24-25`). pstack hit 24 of 24.
- **Change:**
  - decide anything reversible and log it;
  - settle forks a run can settle with a prototype;
  - ask only about irreversible actions or product calls that no experiment can settle;
  - never ask about the factory's own process.
- **Experiment:** rerun the H21 cells and the H40 no-human cells, comparing the factory with this rule against pstack and baseline.
  - Prediction: ask precision 0.9 or more, 0 questions at L2, and cost per pass within 1.3 times pstack's.
  - Kill: precision below pstack's, or a lower A share than baseline (70.6%).

**A2. A check must be seen failing, on a planted break, not on a reverted patch.**
- **Source:** `06-verify-and-ship.md:112,114`.
- **Lab evidence:** the reverted-patch base mostly measures compilation. 27 of 33 fair-base trials fail to build (`experiments/judge-agreement/RESULTS.md:24-28`). Today the judge raises false alarms on 15 of 21 fail verdicts (`FAST-LOOP.md:43-51`).
- **Change:** before a test is trusted as the judge, it must fail on a small planted break in the patched code, and that break must be a behaviour failure, not a build failure. It must also pass on the patch. This is pstack's formal-verification handoff proof applied to tests.
- **Experiment (Tier 0):** on the 33 H17 trials and the H15 wrong-patch set, score agreement with the regrade label with this gate and without it.
  - Prediction: false alarms drop below 30%, with no fewer wrong patches caught.
  - Kill: catches fall, or fewer than half of the trials can run a planted break.

**A3. A generated, proven verification recipe.**
- **Source:** `create-verification-skill/SKILL.md:11-21,40`.
- **Lab evidence:**
  - H16 (`experiments/verification-recipe/HYPOTHESIS.md`) tests only whether the prove step detects bad commands.
  - H10: the loop never reached its judge in 7 of 7 trials, because the test commands were wrong or red on the base (`experiments/completion-audit/RESULTS.md:9,16-19`).
- **Change:**
  - interview the repo;
  - fix a broken base, or report it;
  - add a Doctor and a per-package runner;
  - run the recipe once before use;
  - list what a stand-in environment did that the real target will not.
- **Experiment:** add stage 2 to H16, container trials with the recipe against the current `checks.test`.
  - Prediction: decisive verdicts rise from 23 of 51 to 40 or more, with no loss of precision.
  - Kill: no gain in decisive verdicts.

**A4. A fresh verifier, and findings only when a run proves them.**
- **Source:** `shipping.md:5`; `interrogate/SKILL.md:19,23`.
- **Lab evidence:** none yet. H17 shows that the agent's own tests are a weak judge of right patches (`experiments/judge-agreement/RESULTS.md:29-30`).
- **Change:** the agent that wrote the patch never produces the final verdict. A blocking finding must come with a command whose rerun shows the failure.
- **Experiment (Tier 0, then Tier 1):** on saved patches, compare the author's verdict, a fresh verifier's, and a fresh verifier's with proof required, all against the regrade.
  - Prediction: proof-required has the best precision at equal recall.
  - Kill: more than 25% extra cost for less than 10 points of precision.

**A5. "The kickoff bar is the whole bar."**
- **Source:** `worker.md:4-6`; `autopilot-full.md:16`.
- **Lab evidence:**
  - HARD-51 cost ratio against baseline: 1.65 (`NOTEBOOK.md:67`; `FAST-LOOP.md:27`).
  - The extra cost is skill text and CLI round trips (`experiments/factory-cost/RESULTS.md:25-30`).
  - Removing one detour cut cost to 0.86 of control. It also halved passes on vague asks (`experiments/factory-cost/RESULTS-H36.md:18,23`).
- **Change:** no gate above the stated bar, and problems that already exist on the base do not block. The clarifying step that H36 showed matters stays.
- **Experiment:** on vague2 L0 to L2, 3 trials, run the factory with the cap against an uncapped factory control and baseline.
  - Prediction: L2 cost per pass falls to 1.3 times baseline or less, with no loss of L0 and L1 passes against the control.
  - Kill: three or more passes lost.

**A6. Re-prove by live pass, not by hash flags.**
- **Source:** `maintain-verification-skill/SKILL.md:15-21,33`.
- **Lab evidence:** hash-bound refresh was falsified. False flags were 0.196 on click and 0.472 on attrs, and there were 0 break onsets (`experiments/adaptation/RESULTS.md:11-12`).
- **Change:** take pstack's model:
  - a maintenance pass ends clean, changed or blocked;
  - it edits only the artifact's own directory;
  - a doctor runs before each drive;
  - a hash only sets the schedule and never sends an alarm.
- **Experiment:** replay the same 398 commits, charging a cheap re-prove per flag.
  - Prediction: wall time per re-prove is under 5% of a verify.
  - Kill: the re-prove costs more than the verifies it protects.

**A7. Verdicts bound to a patch-id.**
- **Source:** `shipping.md:7`.
- **Change:** the kernel merge gate compares the head's patch-id with the one in the verdict record.
- **Experiment (Tier 0):** replay rebases from a real history and count the verdicts that would be carried while a fresh verify would reverse them.
  - Prediction: 0 such verdicts, and more than half of re-verifies saved.

**A8. pstack's eval discipline, applied to the pstack arm.**
- **Source:** `eval.md:17,20,22`.
- **Change:** our r1 pstack arm never ran a playbook (`NOTEBOOK.md:100-108`), and pstack was compared only against the old factory on `vague` (`experiments/asking/ANALYSIS-WHY-FACTORY-FAILS.md:7-8`). Add two arms:
  - pstack with an equal-budget `/create-verification-skill` setup phase (`FAST-LOOP.md:67`);
  - a three-line preamble arm.

**Where the factory competes and pstack does not** (section 4):
- locked intent and criteria from a vague ask;
- a feature map that both splits lanes and checks behaviour that was not touched (H20);
- gates enforced by the kernel instead of prose;
- work that continues past merge to deploy.

Every one of these is unverified. On vague asks the factory now only ties pstack (`experiments/asking/RESULTS-H39.md:52-54`). Small builds are saturated for baseline, so the backlog bench has to find headroom first (`experiments/backlog-autonomy/HYPOTHESIS.md:8-10`). Take A1 to A4 from pstack as they are. Effort for a lead over pstack belongs in the four areas above.
