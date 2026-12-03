# Session answers (2026-12-03), verbatim

## 1. Status and baseline result

**Short version: the data says the opposite of "the baseline wasn't great."** On SWE-bench Pro, plain Claude Code (the baseline) matched or slightly beat Claude Code + factory, at about a quarter of the cost. Nobody has run pstack yet, so I can only compare it on design, from your research notes.

## The other folder (`~/github/software-factory`)

- That's v1, on branch `codex/post-publication-docs` (`91e6edc`). It's not where the evals live.
- It has uncommitted edits to three board files: story 55 moved to `done`, with review evidence for PR #3.
- It also has an untracked `docs/factory-v2/` and `docs/research/factory-v2/`. These are Nov 27 copies of the v2 design docs. They've since drifted from the versions in this worktree (TRACKER and ARCHITECTURE both differ).
- All the eval work is here in v2, under `bench/`.

## What the evals show

| Run | Arm | Resolved | Cost | Mean turns |
|---|---|---|---|---|
| Toy tasks (5 tasks) | baseline | 5/5 | $0.17 | ~5 |
| | factory | 5/5 | $2.35 | ~17 |
| SWE-Pro pilot (10 tasks) | baseline | 9/10 | $0.85 | 6.7 |
| | factory | 9/10 | $4.29 | 42.9 |
| **HARD-51 pass 1** (46 graded) | **baseline** | **38/46 (82.6%)** | **$7.84** | **9.5** |
| | factory | 36/46 (78.3%) | $28.19 | 52.5 |

I worked out the HARD-51 row myself from `bench/swe-pro/jobs/hard51-r1/*/regrade/reward.txt`. `summarize.py` hasn't been run on it yet.

- **Head to head:** baseline alone solved 5 tasks, factory alone solved 4, and both failed 4. A 5-vs-4 split is noise.
- **Factory timeouts:** the factory arm hit 4 agent timeouts. Two of those trials scored 0, and one of them (`flipt-3d5a345f`) is a task only the baseline solved. The extra ~5× turns are pushing it into the wall-clock limit.
- **Pass 1 is incomplete:** the run stopped on Nov 30 at 08:37, partway through a factory trial on `qutebrowser-3e21c82`. 4 tasks never ran (3 qutebrowser, 1 tutanota). The two retry passes in the protocol, `hard51-r2` and `r3`, haven't started.

So if something felt "not great," it's probably the factory arm: same resolve rate, about 3.6× the cost, more timeouts.

`★ Insight ─────────────────────────────────────`
- **The harness grades on a fresh copy of the task.** `regrade.py` applies each patch to a fresh image instead of trusting the grade from inside the trial. That explains why in-place grading agreed only 7/10 times for factory but 10/10 for baseline: the factory commits test files, and the hidden test patch then conflicts with that commit.
- **The tasks are too easy to tell the arms apart.** At 80–90% baseline resolve, there's little room for the factory to win. The research doc estimates ~93–155 independent pairs to detect a 10-point gap, and HARD-51 gives ~51. Today it can only show that the factory doesn't make things much worse.
- **Pairing by task:** the protocol pairs each task across arms (McNemar test), so only the 9 tasks where the arms disagreed carry any signal.
`─────────────────────────────────────────────────`

## Factory vs pstack (from the design notes, not from a run)

Comparing them against each other is tracker item B5, still marked `idea`. No pstack arm exists in `bench/swe-pro/arms.py`.

| | Factory v2 | pstack (by poteto, in `cursor/plugins`) |
|---|---|---|
| How a task starts | `/factory:start`, then intake, a ticket with examples, the loop | `/poteto-mode` picks one of 22 playbooks |
| Specs | Intent record and frozen acceptance examples up front | No planning skill: "the best spec is code" |
| Verification | A verifier subagent and the project's test checks | `interrogate`: reviewers on other models must prove each finding by running something |
| Models | Pinned to the session model (Sonnet 5.5 in the bench) | Sends code work to Opus 5.5 at xhigh and uses a review panel of several models |
| Learning from corrections | `factory:improve` turns lessons into principles or checks | `/correct` turns corrections into checks |
| Unattended runs | `FACTORY_UNATTENDED=1` parks a run at a question | Asks in plain text under `-p`; needs its setup's rules file written before the run |

The big catch for a fair test: pstack changes the model and reasoning effort. An arm that runs Opus at xhigh against Sonnet 5.5 measures the model, not the workflow. You'd either pin one model for every arm or report cost per model, as `10-benchmarking.md` §6 says.

## My recommendation

1. **Finish HARD-51 before adding pstack.** Rerunning `run_swe_pro.py --run hard51-r1` resumes and fills in the 4 missing tasks. Then run r2 and r3.
2. **Look at why the factory times out.** Read the transcripts of the 4 timeouts. If the loop's extra steps are burning the clock on SWE-style tasks, add a light path for small, fully specified bugs.
3. **Then add a `PstackClaude` arm** with the model pinned to Sonnet 5.5. A second arm that lets pstack route models as it likes is fine as long as it's labelled.

I can't start those runs from this session: the project rules say evals run only in the isolated runner.

The only file I created is the tally script, `analysis/tally.py`. I started no processes, and no harbor run is active.

## 2. Investigation and round table

I've finished the investigation and the round table. Five panelists on three models each took one area: Fable on whether the eval was valid, Opus on architecture and on outside research, and Sonnet on doc drift and on Claude Code config, checked against the official docs. A Fable moderator then spot-checked their claims against the repo and transcripts and ruled where they disagreed. Nothing in the repo was edited.

## Bottom line: was the eval for the wrong thing?

**Partly, but that doesn't excuse the result.**
- **What it measured:** SWE-bench Pro is one-shot, fully specified work with no human present. The baseline already scores about 83% on HARD-51, so there's little room for the factory to win.
- **What it couldn't see:** the factory's real claims (staying true to intent, controlling drift, work across several sessions). Unattended mode also removed the developer, who is where intent comes in.
- **The prediction was already written down:** your own `POSITIONS.md:52-55` said this benchmark could only show "no worse at bounded cost".
- **The cost half failed.** The factory cost 3.6× more ($0.78 vs $0.21 per solved task) for a resolve rate you can't tell apart from baseline. It timed out 4 times; baseline never did.
- **"It really gets things done" has no evidence behind it yet.** Plain Claude Code got the same things done. The eval that could show the factory's value (B4, the intent and drift suite) was never built.

## What actually went wrong in the factory runs

| Finding | Evidence |
|---|---|
| **~30 calls of fixed ceremony before any code.** 43% of factory tool calls are bookkeeping. | First code edit at call 33 vs call 4 for baseline. 326 `factory run`, 166 `intent`, 144 `config` calls. |
| **Sessions end while work is still running.** The real cause of the timeouts. | flipt-3d5a: the agent pushed a cold Go build to the background and ended with "nothing has built or been tested yet". Baseline sat in a blocking wait loop and passed. 33 of 47 factory sessions ended and restarted, vs 9 of 47 for baseline. |
| **Subagents run in the background by default.** This is documented Claude Code behaviour, not a bug. | The verifier and reviewer returned "Async agent launched". The fix is `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`. |
| **The risk tier is computed on an empty diff.** | `factory tier` at the plan step always returns `low`, so the ceremony can't adapt to task size. |
| **The examples check themselves.** | ansible-de5858 reached `done` with the verifier passing, but failed 9 hidden tests. The same agent wrote the examples from its own reading of the task. |
| **The "one command per Bash call" rule only costs calls.** | It exists to avoid permission prompts, which don't happen under `bypassPermissions`. It's repeated in 10 files and agents ignore it on task work anyway. |
| **The loop almost never finishes.** | Last phase reached in 47 trials: `verify` 29, `done` only 2. |

Moderator rulings on the main disagreements:
- **The async verifier didn't cause the losses.** In ansible it ran fail, fix, pass. The common defect is the turn ending with work unfinished.
- **Verify should be deterministic.** Most of the verifier's steps are fixed commands (`verifier.md:24-64`). That cuts cost but doesn't fix correctness. Examples also need to come from somewhere other than the builder.
- **Delete the one-command rule from the skill text.** Handle permissions with allow rules or a hook instead.

## Doc drift and bloat

- **Stale docs:**
  - `AGENTS.md:17-18,45-50` and `bench/README.md:3,56,76` still describe a 5-task bench with no real trial.
  - TRACKER marks SWE-Pro (B2) as `idea` and has 0 rows `done` out of 57.
  - README, INSTALL and SPINE all list as unverified things the bench has already verified: plugins load, `factory` is on PATH, the SessionStart hook runs.
- **Results aren't saved anywhere tracked.** `bench/swe-pro/results/hard51/` holds only `ids.txt`. The headline numbers live in 283 MB of git-ignored job output.
- **The same facts are kept in several places.** The skill list appears in 5 files and the CLI table in 3. `NOTICE.md:77` links to a file that doesn't exist.
- **Size:** 13.5k lines of tracked Markdown, about 6.4k of it research sources already summarised in SYNTHESIS.
- **The v1 checkout** has stale untracked copies of the v2 docs. Delete or exclude them once you've confirmed they're old; I didn't touch them.
- **Outside research agrees:** an AGENTS.md of about 100 lines works as a map, and context files cost about 20% more tokens without improving results. OpenAI and others use CI checks on doc freshness plus a recurring agent that opens doc fix-up PRs.

## Target architecture for a factory that ships

- **Kernel (plain Python, no model):**
  - `factory begin` replaces about 25 calls: doctor, status, intent, run create, claim, advance.
  - `factory verify` blocks until done. It runs the lock check, the examples and the project checks with timeouts, then writes the verdict.
  - `factory seal` commits and reports, and skips the integrate step when there is no remote.
- **Lanes, chosen from the request rather than the diff:**
  - Fast: begin, build, verify, seal.
  - Full: adds a plan and frozen examples.
  - High risk: stops and waits for a person.
  - The kernel re-checks the tier inside `verify` and moves to a heavier lane if needed.
- **Gates:** only fixed checks block. The model reviewer gives advice, and only at medium or high tier.
- **Hooks and config instead of prose rules:**
  - Turn off background tasks when unattended.
  - Raise `BASH_DEFAULT_TIMEOUT_MS`.
  - Add a Stop hook that blocks while `background_tasks` isn't empty. The docs don't say whether Stop fires in `-p`, so test it.
  - Use allow rules instead of the one-command rule.
  - Run cheap checks on `model: haiku`.
- **Intent and drift:** acceptance examples come from the developer or a separate context. Earlier examples re-run on every verify. A new `factory drift` command reports docs that name missing paths, contradict run records or go over their size budget. That covers your repo and becomes a feature for users.
- **Ceremony budget:** at most 4 kernel calls in the fast lane, at most 8 plus one reviewer in the full lane, first edit by call 8.

## Plan

**Phase 0, this week, no model spend:**
- Commit the HARD-51 summaries and a results index.
- Fix the stale lines and add a `STATUS.md` where every row cites a trial.
- Add doc checks to `check.sh`: links resolve, name lists match the directories, line budgets hold.
- Move the research sources to an archive folder, and merge SPINE and ARCHITECTURE into one file of at most 350 lines.

**Phase 1, lean factory and harness fixes:**
- Build `begin`, `verify`, `seal` and the lanes.
- Fix the harness: run on native amd64, turn off background tasks, and add a check per trial that the plugin loaded and the loop ran.
- Re-run the 9 tasks where the arms disagreed, plus about 6 control tasks, in the isolated runner.
- Exit check: cost at most 2× baseline, zero timeouts, zero sessions ending with work running.

**Phase 2, the B4 intent and drift suite:**
- Tasks run over several sessions with a scripted developer who changes a requirement and contradicts an earlier decision. The developer owns the hidden examples.
- Arms: baseline, baseline plus a notes file, factory, factory-lite, and pstack with the model pinned.
- Publish the pass/fail thresholds before the first run.
- Outside work suggests this is where plain agents break: on EvoCode-Bench, round-5 scores fall below half of round 1, and on SWE-Milestone, solve rates drop from above 80% on single tasks to 38% when the tasks run in a sequence. These papers were read at abstract level only.

**Kill criterion:** stop building the factory and ship a thin skill pack (intent notes, `verify`, a reviewer) if B4 shows any of these:
- the gain in staying true to intent is under 10 points, or its range includes zero;
- the notes-file baseline matches the factory;
- factory-lite comes within 5 points of the full factory;
- pstack beats it at equal or lower cost.

Stop earlier if Phase 1 can't get cost under 2× baseline.

`★ Insight ─────────────────────────────────────`
- **The round table hit the same async behaviour.** All five agents came back as "async launched" and reported later through notifications. That's exactly what broke the factory's verify gate in `-p`, where nothing makes the agent wait.
- **The bench was paired by task,** so only the 9 tasks where the arms disagreed carried any signal. That's why one pass can't settle accuracy but does settle cost: every trial counts toward cost.
- **Outside research gives a consistent picture.** Process frameworks rarely change pass rate on one-shot tasks with strong models; they mostly change cost. The gap shows up on multi-turn and evolving-spec benchmarks, which is the factory's thesis and the eval you haven't built.
`─────────────────────────────────────────────────`

The evidence pack, the round-1 digests, and per-trial data on how far each run got and how much of it was ceremony are in `analysis/` (`evidence.md`, `round1.md`, `classified.json`). That folder can be cleared on reboot, so tell me if you want them kept somewhere durable. All agents have finished and I started no other processes.

Phase 0 needs no model spend. Should I start it on a `chore/` branch?

## 3. Factory vs pstack, goal, dynamic routing, poteto

## Is the factory better than pstack?

**Not yet, and we have no evidence either way.** pstack has never been run on our bench. On the one eval we did run (HARD-51, 46 graded tasks per arm), the factory resolved 36 against 38 for plain Claude Code. It did that at about 3.6× the cost ($28.19 vs $7.84) and with 4 timeouts. Today the factory is a more expensive way to get the same pass rate.

The two are built on different bets, and those bets are what would have to be tested:

| | pstack | factory v2 |
|---|---|---|
| Core idea | A strong model, steered by a library of skills and one-rule principles (`skills/poteto-mode/SKILL.md`) | A kernel holds state and enforces gates; skills drive it |
| Memory between sessions | Almost none; `recall` and `reflect` are opt-in | An intent log, frozen examples and a project state file |
| Enforcement | Mostly prose, plus whatever checks `/correct` and the verification skills generate | A kernel CLI and hooks; in principle the gates are deterministic |
| Cost | Low by default; heavy skills are `disable-model-invocation: true` | High by default: about 30 calls before the first edit |

The factory has one claim pstack doesn't make: it keeps a codebase faithful to developer intent across many sessions as requirements change, and it notices drift. pstack has no store of intent, so that is where the factory could win. SWE-Pro can't test that claim, because each task is a single session with a full spec. That's why the B4 multi-session intent suite is the eval that matters. The pre-registered kill rule still applies: if "baseline + a notes file" or a pinned pstack matches the factory on B4, the factory's ceremony isn't worth keeping.

## The goal, and how we work with it

**Goal:** a long-lived codebase stays true to what the developer meant, across sessions and requirement changes, at a cost no more than about 2× plain Claude Code.

**How it works:**
- The developer states intent.
- The factory turns that intent into things a machine can check: examples, tests and invariants.
- Every later change is checked against all of them, not just the newest. That is how drift gets caught.
- The model handles judgment; the kernel handles what can be decided mechanically.

## Should it handle any request without narrowing too much?

Yes, but the flexibility should come from the model, not from the factory's routing. The bench shows both ways to get it wrong:
- **Over-engineering:** a median of 33 calls before the first edit, and 43% of all calls spent on ceremony.
- **Wrong routing:** in protonmail-c5a2 the factory picked a lane that never even started the loop. Separately, `factory tier` is computed on an empty diff, so it said "low" in 35 of 47 trials (`skills/loop/references/plan.md:16`).

The rule I'd use: **start thin, escalate on evidence, and never charge the cost up front.**
- **Default lane:** what plain Claude Code does, plus one blocking `factory verify` that runs the checks.
- **Escalate** when there's a reason to: the diff touches recorded invariants, a check fails, the diff grows past a size limit, or the developer asks.
- **Decide the tier after the diff exists**, not before.

This doesn't narrow anything, because the model can still do whatever the task needs. The factory only adds checks where it has a reason to.

## poteto's posts

The talk wasn't reachable; YouTube returned only its title, "All Code Is Slop (Except Mine)". What follows is based on the two posts you pasted and pstack's own source files.

**1. "Unstructured agent-facing text is a liability": I agree, and our own data shows it.**
- Every skill says "Run one command per Bash call". Nothing enforces it, and the agents ignored it for task work anyway.
- The plugins hold 202 markdown files and about 4,500 lines with no behavioural evidence; the plugin evals were never run.
- The "lesson" step writes more prose.

pstack's `skills/correct/SKILL.md` gives the remedy as a ladder: **architecture, then types, then a lint whose error names the fix, then a test, and docs only last.** Each new check must be shown to fail on a real past mistake. We should use that ladder in two places:
- on the factory's own text, by running poteto's audit on `plugins/factory`;
- as the factory's lesson step, which should produce a check rather than a paragraph.

One caveat on the ablation step: 3 replicates per arm can only detect large effects. Run on SWE-Pro, where baseline already scores about 83%, it would tell you to delete everything, because there's no headroom for any text to matter. The ablation has to run on tasks where the text is supposed to matter, meaning B4-style multi-session work, with the prune rule written down before the run.

**2. Formally proving implicit invariants: worth adopting where it pays, but not as a default gate.**

pstack itself doesn't make this a default: `create-formal-verification-skill` is opt-in. It targets "a promise the code makes, where a break harms users and tests rarely reach the case that breaks it", such as concurrency, retries, state machines and parsers. Three of its rules fix problems we actually saw:
- **"Able to fail. A check that you have never seen fail proves nothing."** In flipt, the accept and reject examples ran the identical `go test` command, so they could never disagree. In ansible-de5858, examples the agent wrote itself passed while 9 hidden tests failed. `factory verify` could enforce this mechanically: every frozen example must fail on the base commit and pass on the change.
- **"Findings stay findings."** Never weaken a property or a model until it passes.
- **Turn every fixed bug into a test.** That is cheap and mechanical. A bug-fix lane can require a test that fails before the fix and passes after it.

`skills/interrogate/SKILL.md` adds one more: a reviewer finding survives only if a run proves it. Our reviewer currently gives opinions. Requiring a reproduction for each finding would cut both noise and cost.

The best first target for a formal model is the factory kernel itself. Its lock, freeze and phase transitions form a state machine, and our transcripts show sessions ending mid-verify.

**3. Saying "empirically" and writing "delusional" prompts: partly useful.**
- The "empirical" trick works because it pushes the model to run things instead of reasoning about them. A factory should get that from structure, by having verify block on a real run, not from a magic word in a prompt.
- Ambitious goals like "make it 100x faster" or "delete half the codebase" are good prompts for a human to fire occasionally at exploration work. As standing instructions in the factory they would push cost up, and cost is already our biggest failure.
- I know of no measurement for either trick; if we want an answer, it's a cheap arm to add to the ablation.

`★ Insight ─────────────────────────────────────`
- pstack and the factory meet on one point: **verification is the spine, and a check has to be able to fail.** Our weakest gate was the frozen examples, which the agent wrote itself and never had to see fail. Making each example fail on the base commit fixes that with no model call.
- The `/correct` ladder is the drift-control answer for docs too. Every rule written as prose is a claim nothing enforces. Enforcing it as a lint or test, or deleting it, is how you avoid ending up with 4,500 unchecked lines.
- The flexibility question isn't "how many lanes do we need?". It's "when does the factory get to spend tokens?" The answer is: after there is evidence, never before.
`─────────────────────────────────────────────────`

## What I'd add to the plan

**Phase 0** (no model spend):
- Run poteto's text audit on `plugins/factory`: classify each instruction, convert the mechanical ones to checks, and delete the ones that only restate code.
- Make the stale docs fail `scripts/check.sh` instead of fixing them by hand.

**Phase 1:**
- `factory verify` blocks and requires every frozen example to fail on the base commit and pass on the change.
- The bug-fix lane requires a test that fails before the fix and passes after it.
- Reviewer findings must come with a reproduction.
- The lesson step produces a check instead of prose.

**Later, opt-in:** a formal-verification module whose first target is the kernel's state machine.

**Phase 2:** B4 with a pinned pstack arm, as already planned.

Should I start Phase 0 on a `chore/` branch? I haven't changed anything in the repo yet.