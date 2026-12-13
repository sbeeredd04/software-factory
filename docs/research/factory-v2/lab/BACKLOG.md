# Research backlog from the reading signal (2026-12-10)

Status: plan, not results. It turns the project's skill list, reading list and daily log into
candidate hypotheses for the lab. It does not change [GOAL.md](GOAL.md) or
[FAST-LOOP.md](FAST-LOOP.md); the queue in [NOTEBOOK.md](NOTEBOOK.md) stays the source of
what runs next.

## How to read this

- Facts about outside sources are second-hand, taken from the signal text only. None of the
  sources were read for this backlog. Numbers marked "per FAST-LOOP.md" were read by a
  subagent through a fetch tool that summarises pages, so check them before citing.
- EV and cost are judgement scores from 1 to 5, not measurements.
  - EV: how much a positive result would move what GOAL.md and FAST-LOOP.md say a harness
    can move: mean cost per trial (1.5x baseline is the binding criterion; HARD-51 was 1.65),
    self-inflicted failures, an honest done (judge agreement), and vague asks.
  - Cost: 1 is under an hour with no model; 3 is one Tier 1 round; 5 is a Tier 2 run.
- Rank is EV divided by cost; ties go to higher EV, then lower tier.
- Tiers: 0 no model (replay saved trials or static checks); 1 mini bench in the isolated
  runner (at most 10 points of weekly quota per round, `--max-weekly 0.9`); 2 SWE-bench Pro,
  confirmation only, on the frozen held-out set.
- Skill type follows the principle in
  [proposals/verification-skill.md](proposals/verification-skill.md): work that many runs or
  people need without being asked becomes a reusable skill; a one-off setup audit also becomes
  a skill (one-off audit). "Not a skill" means a setting, a kernel check or an experiment.
- Who can run what: anything that needs a live agent session (`/context`, `/doctor`,
  `--advisor`, sandbox settings) runs only in the isolated runner. Anything that changes the
  kernel, the gate or SPINE is approval-gated.

## Top 10

| Rank | Id | Hypothesis in one line | Tier | EV | Cost | Skill type |
|---|---|---|---|---|---|---|
| 1 | B1 | A locked-grader replay raises verify's agreement with the regrade | 0 | 5 | 1 | reusable |
| 2 | B2 | Done claims made before the last edit predict wrong status | 0 | 4 | 1 | not a skill (kernel) |
| 3 | B3 | Unattended runner settings cause hidden stalls and denials | 0 | 3 | 1 | one-off audit |
| 4 | B4 | Factory trials lose more prompt cache than baseline | 0 | 3 | 1 | one-off audit |
| 5 | B5 | Cutting always-loaded text cuts cost on tight specs at no pass loss | 0, then 1 | 5 | 2 | one-off audit + ratchet |
| 6 | B6 | One claim-check line repairs false user claims | 1 | 4 | 2 | not a skill (one line) |
| 7 | B7 | A deterministic spec score predicts which dev tasks fail | 0 | 2 | 1 | reusable |
| 8 | B9 | Agent instructions in the repo do not load as intended | 0 | 2 | 1 | one-off audit |
| 9 | B10 | Kernel tests leave logic mutants alive outside verify | 0 | 2 | 1 | one-off audit |
| 10 | B8 | The current gate would have passed half or more of later-withdrawn changes | 0 | 3 | 2 | reusable |

Ids are stable labels, not ranks. The rest, by ratio: B12, then B13, B14, B11, B15, B17, then
B16, B18.

## Entries

### B1. Locked-grader replay of the completion judge

- Source items: replay a factory failure list against the completion gate; locked-grader
  self-improve loop; outcome-based review eval (Anthropic, PRs doubled every 45 days); external
  test bar the factory cannot edit (James Ward's MCP SDK factory); evals are reading failures
  (Hamel Husain post). All second-hand, per signal.
- Theory: verify said fail on 15 correct patches out of 21 fail verdicts in quality3-r1
  (FAST-LOOP.md). A retry loop cannot help until the judge agrees with the truth. A grader the
  agent cannot edit (the pristine regrade label) makes each judge change measurable in minutes.
- Falsifiable prediction: a judge change that aims at the agent's new tests and reads the base
  test by test cuts false fails (15 of 21 fail verdicts in quality3-r1) by at least half
  without passing any of the 6 wrong patches it caught before (of 12). If false fails do not fall, or wrong patches
  start passing, the prediction fails.
- Cheapest experiment and tier: Tier 0. `experiments/judge-agreement/run.sh` over
  `corpus.tsv`, scored against `regrade` in
  `bench/swe-pro/results/quality3-r1-forensics/forensics.jsonl`, with the H15 set as the locked
  check set.
- Expected value and cost: EV 5 (honest done is a secondary endpoint and the precondition for
  any verify-and-retry gain; H3). Cost 1.
- Dependency note: already queued (NOTEBOOK research queue item 1; pre-registered as H17). This
  entry adds no new run; it ties the reading items to it. Kernel changes that come out of it are
  approval-gated.
- Skill type: reusable. A `gate-replay` skill that replays any judge change against the
  locked corpus before it is proposed, run after every gate change.

### B2. Hash-bound evidence: a done claim goes stale when its file changes

- Source items: hash-bound evidence (EOS, second-hand); done_when contract, file state, sensors,
  exits and walls (harness engineering article by 0xTrackmind, second-hand).
- Theory: GOAL.md counts "done claimed with no test run after the last edit" as a
  self-inflicted failure. If evidence carried the hash of the files it covers, a later edit
  would mark it stale and the status report would be honest. A search of `claims.py` and
  `seal.py` found no hash on evidence today; `tickets.py` hashes only frozen examples.
- Falsifiable prediction: in the saved factory trials, trials whose last test run came before
  their last edit are wrong (regrade disagrees with the reported status) more often than the
  rest. If the rates are equal, binding evidence to hashes would not change honest status.
- Cheapest experiment and tier: Tier 0. From saved trajectories, order edit and test-run steps
  per trial, flag "edit after last test", cross with regrade and the reported status.
- Expected value and cost: EV 4 (honest status, H3). Cost 1 for the replay; the kernel change is
  separate and larger.
- Dependency note: needs step order from trajectories; `forensics.jsonl` has per-trial
  counts, not order, so the stream files are read. The kernel change is approval-gated.
- Skill type: not a skill. A kernel rule in claims or verify.

### B3. Unattended runner settings audit

- Source items: feedbackDrafts off for unattended runs; Claude Code 2.1.340 (accept-edits asks
  before every `mv`; headless runs need `Bash(mv *)`; frontmatter over 64 KB stops a skill
  loading); 2.1.339 (hooks that edit tool input will change; Stop-hook fix); 2.1.341 (scheduled
  tasks ran twice, background sessions repeated prompts, piped test failures not marked failed);
  2.1.337 (background skills). All second-hand, per signal.
- Theory: a setting built for an attended developer can end or slow an unattended run (H2).
  An approval prompt nobody answers is a self-inflicted failure.
- Falsifiable prediction: at least one saved factory trial shows a permission denial or an
  approval prompt caused by a setting the audit would flag. Zero such trials falsifies it for
  the bench; the audit still applies to the project's scheduled runs.
- Cheapest experiment and tier: Tier 0. Count `permission_denials` and
  `approval_required_seen` per arm in `forensics.jsonl`; grep the denied commands for `mv`;
  list the runner's settings and the factory hooks that rewrite tool input (the PreToolUse
  `factory guard` is the candidate).
- Expected value and cost: EV 3. Cost 1.
- Dependency note: the bench pins one Claude Code version (2.1.332 in lab2-brief), so version
  fixes need a written harness change before the held-out run, never during it.
- Skill type: one-off audit. A `runner-audit` skill that checks a headless setup against a
  dated list of known changes and reports what to set.

### B4. Prompt-cache hit rate per arm

- Source items: design the factory harness to be prompt-cache safe; Prompt Caching Is
  Everything (Thariq: caches are prefix matches, keep the static prefix stable, alert on hit
  rate); MiniMax Code report (same model in 8 harnesses, tokens per task up to 2.3x apart,
  prefix-freeze section). All second-hand, per signal.
- Theory: mean cost is the binding criterion (1.65x on HARD-51). Anything that changes early
  context between turns, such as hook output or a status line, breaks the cached prefix and
  bills full price for every later turn.
- Falsifiable prediction: the share of input tokens read from cache is lower in factory trials
  than in baseline trials. If the shares are within 5 points, caching does not explain the cost
  gap.
- Cheapest experiment and tier: Tier 0. Sum cache-read and uncached input tokens per trial from
  saved stream files (`summarize.py` already reads `cache_read_input_tokens`); compare arms.
- Expected value and cost: EV 3. Cost 1.
- Dependency note: none. If the gap is real, B5's cut is where it gets fixed.
- Skill type: one-off audit, folded into B5's context audit.

### B5. Ceremony and context budget cut

- Source items: context budget audit with `/context` and `/doctor` prompt-audit, one cut,
  re-measure (Dec 6 lesson); Unhobbling agent harnesses (Lance Martin, Anthropic); Freehand
  (minimal harness); HarnessTax (Berkeley / Arena); one-way ratchet with a byte ceiling on agent
  instruction files (Velocity from Mechanisms, Not Trust); Python vs C hook timing. Numbers per
  FAST-LOOP.md: a verification ritual added about 23 percent cost and a per-call reviewer about
  89 percent with no accuracy gain on an illustrative toy benchmark; Freehand's minimal harness
  loses by 6.7 points on Sonnet 5.5; the HarnessTax median cost tax is 1.33x. Hook timing per
  signal: 1.3 s per ticket, under 3 percent of a run, from one team's measurement.
- Theory: H1, ceremony tax. Every always-loaded rule and every mandatory step costs turns on
  tight specs. Keep only what a recorded failure paid for.
- Falsifiable prediction: removing the always-loaded text and steps that no logged failure
  justifies lowers factory's mean cost per trial on the toy hard tasks by at least 15 percent,
  with full passes no lower than before. If cost falls less, or passes fall, the cut is wrong.
- Cheapest experiment and tier: Tier 0 first: count bytes loaded before the first prompt
  (SessionStart output, skill descriptions, instruction files) and time `factory guard` over
  1,000 synthetic calls. Then Tier 1: the queued tight-overhead run, before and after one cut.
- Expected value and cost: EV 5 (cost criterion, H1). Cost 2.
- Dependency note: Tier 1 part is NOTEBOOK queue item 3. The byte-ceiling ratchet would be a
  `check.sh` step, which is approval-gated. Freehand's result reverses on Sonnet, so report per
  model.
- Skill type: one-off audit (`context-audit`) plus a ratchet check in the gate.

### B6. Claim-check line against false user claims

- Source items: TPR-Bench, Proceeding After Seeing (arXiv 2612.01056; numbers per FAST-LOOP.md:
  46 percent repair on Sonnet, 96 to 100 percent with an instruction to check the user's
  message against the repo).
- Theory: H5. A stack can differ cheaply on behaviour: an agent that checks a user's reasons
  against the repo grounds a vague or wrong ask better.
- Falsifiable prediction: with one line in the factory's instructions, the factory arm repairs
  at least 30 points more false claims than baseline on paired true and false claims, with no
  drop on the true-claim items.
- Cheapest experiment and tier: Tier 1. The behaviour probes in FAST-LOOP.md Tier 1: about 20
  paired items on small Python repos, 3 arms.
- Expected value and cost: EV 4. Cost 2.
- Dependency note: probe items should be authored blind, like the vague set (queue item 4).
- Skill type: not a skill. One line in intake or the always-loaded instructions.

### B7. Spec score before a run

- Source items: score task specs on clarity, actionability, fidelity, efficiency (DX Agent
  Effectiveness report, second-hand).
- Theory: H5. If a cheap score predicts which tasks fail, the factory can spend clarification
  or grounding only where the spec is weak, and keep tight specs near baseline cost.
- Falsifiable prediction: on HARD-51, a deterministic score (named files or symbols, stated
  expected behaviour, an example) separates the 4 all-fail and 17 mixed tasks from the 30
  all-pass tasks better than chance (AUC above 0.65). If not, the rubric is not worth a gate.
- Cheapest experiment and tier: Tier 0. Score the 51 dev prompts with a stdlib script; compare
  with the per-task outcome table.
- Expected value and cost: EV 2. Cost 1.
- Dependency note: dev set only. A model-graded rubric would be Tier 1.
- Skill type: reusable, as an intake step, if it predicts.

### B8. Outcome eval from the factory's own reverts and gate misses

- Source items: audit revert rate before expanding factory scope; start an IMPOSSIBLE.md
  failure ledger and rerun it later (Addy Osmani essay); outcome-based review eval (Anthropic);
  name the factory's current bound before adding agents (swyx). All second-hand, per signal.
- Theory: this repository's history holds real outcomes: withdrawn kernel changes (97478d6),
  hunt findings, fix-forwards. A gate that passed them is a gate miss with one source of truth.
- Falsifiable prediction: the current gate (`scripts/check.sh` plus verify) would have passed
  at least half of the changes later withdrawn or fixed. If it would have caught most, the gate
  is not the bound.
- Cheapest experiment and tier: Tier 0. List withdrawn and fixed-forward commits from the log
  and the NOTEBOOK; replay the gate on each parent plus change; keep the list as the ledger.
- Expected value and cost: EV 3. Cost 2.
- Dependency note: shares the corpus format with B1. A plain grep for "revert" in the log finds
  0 of 341 commits, so the list comes from the NOTEBOOK and hunt notes.
- Skill type: reusable. A `failure-ledger` skill that records each miss with a rerun command.

### B9. Which instruction files load, and memory into files

- Source items: one instruction source across harnesses (AGENTS.md imported by CLAUDE.md);
  promote auto-memory notes into AGENTS.md (memory to files); Claude Code skips AGENTS.md when
  any CLAUDE.md is above you (second-hand); Interoperable Context letter (keep what matters in
  files); Devin cloud setup as portable config; shared-surface cloud agents skip personal skills
  (Grok Build); Your agent should use a file system (Thariq). All second-hand, per signal.
- Theory: H4. Guidance that lives in memory or in a file that does not load cannot shape the
  next run. This repository's CLAUDE.md links AGENTS.md as a Markdown link, not an import.
- Falsifiable prediction: in a fresh session in this repository, AGENTS.md content is absent
  from loaded context unless imported. If it loads anyway, no change is needed.
- Cheapest experiment and tier: Tier 0 static listing of instruction files, imports and memory
  notes; the load check itself is one isolated-runner session reading `/context`.
- Expected value and cost: EV 2 (affects contributors and installed projects, not the bench
  repos). Cost 1.
- Dependency note: editing CLAUDE.md or AGENTS.md is a contributor-guidance change; needs a project decision.
- Skill type: one-off audit (`instructions-audit`), run once per project.

### B10. Mutation testing on kernel modules

- Source items: mutation testing on factory config.py with mutmut 2.5.1, kill one logic survivor
  (Dec 9 lesson; 3.10.0 reportedly failed on subprocess tests). Second-hand, per signal.
- Theory: tests that pass on mutants do not guard the logic. The NOTEBOOK records a mutation
  pass on verify that found ten survivors; other modules are unmeasured.
- Falsifiable prediction: `config.py` (124 lines) has at least one surviving logic mutant
  under the current suite. Zero survivors falsifies it.
- Cheapest experiment and tier: Tier 0. mutmut 2.5.1 in a scratch venv outside the repo
  (a tool, not a dependency), one module, read survivors, add one test.
- Expected value and cost: EV 2 (kernel quality, not trial outcomes). Cost 1.
- Dependency note: extension of an existing practice. New tests go through `check.sh`.
- Skill type: one-off audit (`mutation-audit`) per module.

### B11. Deny pushes and remotes to non-allowlisted hosts in unattended runs

- Source items: deny `git remote add` and push to non-allowlisted remotes; sandbox and strict
  egress allowlist on one session with a fake "backup skill" push (Dec 10 lesson); Unit 42
  report of a fake skill on 531 sites telling agents to push the repo; sandbox covers the shell
  only, not WebFetch, hooks or MCP servers; Varlock (secrets out of agents' reach); Managed
  Agents permission policies; keep a logged-in browser MCP out of sessions that read untrusted
  pages. All second-hand, per signal.
- Theory: a prompt rule does not stop a planted instruction; a permission wall or a sandbox
  does. The factory's PreToolUse `guard` already sees every Bash call.
- Falsifiable prediction: a synthetic Bash call `git remote add x <url>` or `git push <url>`
  passes the current guard. If the guard already refuses it, only the sandbox drill remains.
- Cheapest experiment and tier: Tier 0. Feed synthetic tool inputs to `factory guard` and read
  the verdicts. The sandbox drill with a fake page is Tier 1 in the isolated runner, no bench.
- Expected value and cost: EV 2 for the endpoints (bench arms already disable web tools), high
  for safety. Cost 2.
- Dependency note: do this before any unattended run that fetches the web. A guard change is a
  kernel change; approval-gated.
- Skill type: not a skill for the deny rule (a hook); one-off audit for the egress drill.

### B12. Deterministic spec-adherence check in the gate

- Source items: deterministic spec-adherence check (catch silent instruction overrides); "I
  Know Better Than You" (arXiv 2612.03914; signal reports 42.8 percent of prompts with a silent
  override on Opus 5.5, preprint, judge agreement unread).
- Theory: a model does not flag its own deviations; a check that maps each frozen criterion to
  evidence in the diff or a test run does.
- Falsifiable prediction: on the Tier 1 override probes, a deterministic criterion-to-evidence
  check flags at least 70 percent of silent overrides with under 10 percent false flags.
- Cheapest experiment and tier: Tier 0 on saved trials is weak (dev tasks have no frozen
  criteria in the prompt); Tier 1 probes as in FAST-LOOP.md.
- Expected value and cost: EV 4. Cost 3.
- Dependency note: gate change, approval-gated. Pairs with B6 probes in one round.
- Skill type: not a skill. A gate check.

### B13. Skill with and without, scored by a blind judge

- Source items: with/without replay of one skill scored by a blind judge (Dec 5 lesson); How
  Uber evals 1 million skill invocations a month (aim for a 70 to 90 percent eval pass rate,
  not 100); write skill descriptions as triggers with a Gotchas section (Thariq); try Skill
  Creator and Superpowers, do not install the whole list; Storybook skills that sync with the
  installed version. All second-hand; FAST-LOOP.md notes the Uber article was not readable.
- Theory: a skill that does not change outcomes is pure cost (H1).
- Falsifiable prediction: for one factory skill, a blind judge prefers the with-skill run in at
  least 7 of 10 replayed prompts. 5 or fewer means the skill is a cut candidate for B5.
- Cheapest experiment and tier: Tier 1. 10 prompts by 2 conditions in fresh sessions; the
  existing `bench/swe-pro/judge.py` style judge with tools removed.
- Expected value and cost: EV 3. Cost 3.
- Dependency note: after B5's Tier 0 count, which names the costliest skills.
- Skill type: reusable (`skill-eval`).

### B14. Strong advisor on a cheap main model

- Source items: advisor tool, Sonnet main plus Opus advisor (Dec 7 lesson, docs); Copilot Fusion
  multi-model routing tops a coding agent index at a third of the cost. Second-hand, per signal.
- Theory: a strong model at decision points may lift pass rate for less than running it
  throughout.
- Falsifiable prediction: on the toy hard tasks, the advisor arm's cost per solved task is
  below the plain Sonnet factory arm's.
- Cheapest experiment and tier: Tier 1, one extra arm.
- Expected value and cost: EV 3. Cost 3.
- Dependency note: GOAL.md fixes `claude-sonnet-5-5` for every agent and subagent, so this is
  an exploratory arm only and needs an amendment before it touches the held-out run.
- Skill type: not a skill. A runner setting.

### B15. Outage drill: resume from file state

- Source items: kill an overnight run mid-task and confirm it resumes or hands off; outage
  Dec 6 to 7, about 53 minutes; same-thread scheduled automations (Antigravity). Second-hand.
- Theory: H2. Unattended work that cannot resume from files loses whole runs.
- Falsifiable prediction: a factory run killed mid-task resumes to the same ticket state from
  `.factory/` with no lost evidence. A lost or repeated step falsifies it.
- Cheapest experiment and tier: Tier 0 check of scheduled-run logs for the outage window, then a
  Tier 1 kill drill in the isolated runner.
- Expected value and cost: EV 2. Cost 2.
- Dependency note: none.
- Skill type: one-off audit (`resume-drill`).

### B16. Agent-filed friction reports and proposed instruction updates

- Source items: always-on papercut skill (agents file their own friction reports, Uber
  article); Stop hook that proposes CLAUDE.md updates (Dec 4 lesson); poteto's advice to move
  guidance from prose into types and checks. Second-hand, per signal.
- Theory: H4. Friction the agent hits once should become a check, not a note.
- Falsifiable prediction: across 20 saved factory trials, an offline reader finds at least 5
  repeated frictions that one check would remove.
- Cheapest experiment and tier: Tier 0 offline read of saved streams; the live hook is Tier 1.
- Expected value and cost: EV 2. Cost 3.
- Dependency note: feeds `factory:improve`. A Stop hook change is approval-gated.
- Skill type: reusable.

### B17. Read-only codebase audit against poteto's 7 layers

- Source items: run Layton_Gott's audit prompt read-only on the factory; score against poteto's
  7 layers (judgement pushed into deterministic checks). Second-hand; the 7-layer list itself is
  not in the signal.
- Theory: an outside checklist finds rules that a tool could decide instead of a prompt.
- Falsifiable prediction: the audit names at least 3 prose rules in skills that a lint or test
  could enforce.
- Cheapest experiment and tier: Tier 1 in form (needs a model), but one read-only session, no
  bench.
- Expected value and cost: EV 2. Cost 2 (one isolated-runner session, but a model run all the
  same). Its output is hypotheses, not a measurement.
- Dependency note: read the 7-layer source first; nothing in this backlog states its layers.
- Skill type: one-off audit.

### B18. Same task through other harnesses

- Source items: one factory task through Freehand vs Claude Code; Google AI Ultra plan in seven
  third-party harnesses (pilot); `codex exec --cloud` (Codex CLI 0.175.0); opencode vs Claude
  Code on 29 tasks (pass equal, time and cost lower, one run). Second-hand, per signal.
- Theory: the harness moves cost more than pass rate.
- Falsifiable prediction: none for GOAL.md; it fixes one harness.
- Cheapest experiment and tier: Tier 1, one task, outside the lab protocol.
- Expected value and cost: EV 1. Cost 4.
- Dependency note: out of scope until GOAL.md is amended.
- Skill type: not a skill.

## Merged

- Push deny, sandbox egress drill, Unit 42 campaign, Varlock, Managed Agents policies,
  browser MCP note: B11.
- Failure-list replay, locked grader, Autoresearch Engineering course and the Argona post that
  links it (locked-grader source), external test bar, outcome-based review eval, Hamel Husain
  on reading failures, poteto's "strong claim, run evals": B1.
- Revert-rate audit, IMPOSSIBLE.md ledger, swyx's "name the bound": B8.
- Memory to files, one instruction source, which file loads, Interoperable Context, Devin
  portable config, Grok team skills, file-system state, Thariq's pinned writing thread (an
  index): B9.
- Context budget audit, Freehand, Unhobbling, HarnessTax and TekonBurns' summary of it,
  byte-ceiling ratchet, hook timing, Seeing like an Agent (Thariq; revisit tools as models
  change): B5.
- Prompt-cache safety, MiniMax prefix-freeze: B4.
- Skill with/without, Uber, skill descriptions as triggers, Skill Creator and Superpowers,
  Storybook synced skills, anthropics/skills, Thariq's skills post bookmark and livestream,
  "Using Skills well is a skill issue", the curated skills and repos list (darkzodchi; vet
  before installing): B13.
- done_when contract and hash-bound evidence, the harness engineering article and the
  0xMesprit quote that points to it: B2.
- Papercut skill and Stop hook proposing instruction updates: B16.
- Advisor tool and multi-model routing: B14.
- Version and setting notes from 2.1.337 to 2.1.341: B3.

## Dropped

- X posting, growth and format checks (swipe file, hooks, video vs text, carousels, Tobi's
  thread, Addy's writing advice): social or growth.
- Posts with no claim stated in the signal: Steve Yegge talks and factory numbers, Matt Pocock
  PR and named pattern, theo bake-off, bcherny workflow and checklist, Ryan Lopopolo clip,
  vineerpasam carousel (image not read), Matt Pocock AFK walkthrough (pointer only).
- Market news: Cognition raise, OpenAI and Grok Build access, Grok University.
- Playground plugin for visual decisions: no link to the endpoints.
- Codex composer predictions: a Codex UI setting, not in the bench harness.
- Turing Post roundups: titles only, papers not read.
- Building agents with the Claude Agent SDK and Why even non-coding agents need bash (Thariq):
  general guides with no claim in the signal that one experiment could test.
- poteto's ready-to-paste prompt: the signal gives only bookmark counts, not the prompt.
- Nine workflows adapted from Addy's essay: a repackaging of the essay; its parts are in B8 and
  the ambition-ladder drop below.
- 2x / 5x / 10x / 100x ambition ladder: a planning habit with no falsifiable prediction; its
  IMPOSSIBLE.md part lives in B8.
