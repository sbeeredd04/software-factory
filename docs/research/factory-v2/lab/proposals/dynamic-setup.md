# Proposal: dynamic setup (each repo's factory generated from evidence)

Status: design only, 2026-12-13. Nothing here is built. It extends
[verification-skill.md](verification-skill.md) and the v3 direction in [../PLAN-V3.md](../PLAN-V3.md)
and [../EXPLAINER.md](../EXPLAINER.md) sections 7 and 8. "Today" means the released plugin
(`plugins/factory`, kernel `plugins/factory/bin/factory`). The released kernel's docstrings cite
an AD-17 (feature map) that the lab copy of [SPINE](../../../../factory-v2/SPINE.md) does not have
yet; the lab SPINE stops at AD-16.

## Problem

- Setup records the test command it is given and cannot run it (`allowed-tools: Bash(factory *)`).
  `factory doctor` checks the factory's own files, not the project.
- Principles are text in the intent log. None has a check.
- Risk comes from `defaults.toml`: four protected globs and two line counts, the same for every repo.
- The audit ([../audit/FACTORY-AUDIT.md](../audit/FACTORY-AUDIT.md)) found setup, principles and
  improve untested, the principles stop at start harmful as placed (H26c, H36), and the tier parks
  harmful: the raise-on-fail was removed ([tier-from-the-diff.md](tier-from-the-diff.md)); the
  size park is still live on the lab branch and is dropped in the v3 plan. So this design must not
  add stops.

A hand-tuned factory observed in one private project ships reliably. What it relies on is scripts
that refuse, not prose: a merge gate on the exact head, path claims across worktrees, a stall rule,
generated status files, a principles change protocol with a check for stale citations, and a
learner after each batch. That is an observation of one project, not a measurement. Section 6
says which of these become generic modules.

## Rules every part follows

1. **Resources plus a few gates** (EXPLAINER H42). Help and audit are optional entries. Nothing
   here is a step that start must pass through. Unattended runs never wait on the director.
2. **The skill drafts, the kernel proves.** Skills may not write state (AD-4). AD-11 allows only
   check commands already recorded, and setup's `allowed-tools` is `Bash(factory *)`, so nothing
   can run a command before it is recorded. Every "prove" is therefore a kernel subcommand that runs
   the candidate in a scratch worktree and records the result.
3. **Draft until proven.** A generated artifact that has not run is a draft. A draft is never used
   as a gate; verify reports it as `unproven`.
4. **Bound to its inputs, re-proved lazily.** Each artifact records the sha256 of the files it
   depends on. H24 falsified the naive rule: with every lockfile, config and workflow bound, false
   flags were 0.196 (click) and 0.472 (attrs), and recall is untested because no break happened
   ([../experiments/adaptation/RESULTS.md](../experiments/adaptation/RESULTS.md)). So:
   - bind only files the artifact's own commands read (not all workflows; a workflow is bound only
     when the command was taken from it);
   - check hashes at use (`begin`, `verify`), not on every commit;
   - a hash change triggers a re-prove (one run), not a regeneration; regenerate only when the
     re-prove fails;
   - backstop: any verify run that counts zero tests, exits 126 or 127, or hits a collection error
     marks the recipe `broken` whatever the hashes say. This catches causes outside the bound set,
     which H24 counted as misses.
   - false flags are accepted as cost, not hidden: a re-prove is one run (click's took about
     3 s at commit 0), and lazy checking folds every flag between two tickets into one re-prove.
5. **A check counts only after it fails on a planted break.** H41 held on one wrong patch out of
   four (P1 and P3 falsified; [../experiments/planted-break/RESULTS.md](../experiments/planted-break/RESULTS.md)),
   so this rule is thin evidence for verify and an unverified extension for principle checks. A
   principle or gate without a check stays advice: the one written instruction measured this way
   (write an example first) was followed in 0 of 61 runs
   ([../experiments/completion-audit/RESULTS.md](../experiments/completion-audit/RESULTS.md)).

## Files under `.factory/` (AD-5 amendment)

```text
.factory/
  profile/
    manifest.json        # kernel-owned: one record per artifact (below)
    facts.json           # kernel-written repo facts: languages, runners, configs, CI files, harness
    recipe.toml          # verification recipe (section 3)
    risk.toml            # risk classes and the gates each adds (section 5); always protected
    principle-checks.toml  # check per principle id (section 4)
    drafts/              # skill-written proposals; the kernel validates and proves them
  audit/<kind>.json      # last audit report per kind, with the commit and input hashes it read
```

A manifest record: `{artifact, schema, generator_version, inputs: [{path, sha256}],
proven_at: <commit>, proof: {command, exit, tests_counted, seconds, log}, status:
draft|proven|stale|broken, approved_by: director|null}`. The guard (AD-11) treats `profile/`
like run records: only `factory` commands write it. `drafts/` is the one place a skill writes,
through `factory profile propose <kind> --file <path>`, which copies and validates the schema.

## 1. factory:help

| Kernel | Skill |
|---|---|
| `factory diagnose`: read-only JSON from what exists (`doctor`, `status`, `next`, open parks, feature map counts) plus each manifest record's status, stale inputs, and audit age | Ask what the director wants in one message (or take the ask as given), read `diagnose`, then act or suggest one next skill |

Routing: unhealthy install to `factory:setup`; missing or broken recipe to the recipe step;
"is my setup right" and cleanup asks to the catalogue entries in section 8; product values to `factory:principles`; a build ask to
`factory:start` with the ask word for word; a status question to `factory status`. Help acts on
its own only when the route is read-only. Anything that writes needs the director's yes in the
session. Events and unattended runs enter through start, never help.

AD-14 amendment: start stays the only entry that begins work. Help is an entry that chooses, and
it hands work to start unchanged.

Writes: none. Test (needs a model, so it runs in the isolated runner only):
- Fixed set of 30 asks over 6 prepared repo states (fresh, unhealthy, recipe stale, recipe broken,
  a parked run, healthy), each with the correct route labelled before the run.
- Prediction: at least 27 of 30 routed as labelled; the tracked tree, `.factory/` and
  `git worktree list` byte-identical before and after every case.
- Falsified if fewer than 27 or any byte differs. A second check, on fresh repos only: help plus
  start must not take more director turns to the first verified change than start alone.

## 2. factory:audit (read-only, one-off)

Four kinds here; section 8 adds the cleanup kinds. The kernel gathers facts and runs commands; the skill judges and writes findings.
Every finding cites `file:line` or a recorded run. Proposals become tickets through intake when
the director approves; the audit changes nothing in the repo.

| Kind | Kernel collects | Skill reports |
|---|---|---|
| setup | candidate commands from CI steps, package scripts and runner configs; each run by `factory prove` in a scratch worktree (`git worktree add --detach HEAD`, removed after) | missing test script, runner mismatch, unrunnable command, base already red (failing ids listed), CI and local disagree, H13 hazards: PYTHONPATH leaks, submodules, generated files, relative symlinks |
| harness | key names in project `.claude/settings.json`, presence (not content) of local settings, enabled plugins, hook commands, MCP server names | check commands not allowed (prompts ahead), hooks that deny factory commands, plugin name collisions. Each claim about Claude Code behaviour cites current docs, checked when the skill is written |
| prompts and skills | every path, script and backticked command in CLAUDE.md, AGENTS.md and project skills, resolved against the tree and PATH; always-loaded byte count | stale references (mechanical), rules that contradict (two citations each, from a fresh agent), duplicate rules, rules with no check |
| principles | per active principle: check present, proven on a planted break, last time it failed | coverage, dead checks (never failed in N weeks), principles whose source line changed |

Secrets: the harness audit prints key names only, never values or environment contents. A test
plants a fake token in settings and the environment and greps every output for it.

Writes: `.factory/audit/<kind>.json` through `factory audit save`, and nothing else. Each report
records the commit and the hashes of the files it read; help shows a report as stale when they
differ, and nothing re-runs an audit without being asked.

Test:
- 12 repos, 6 with known hazards from H13 and H16 and 6 fresh, each seeded with defects chosen
  before the run: wrong runner, missing script, stale path in CLAUDE.md, two contradictory rules,
  a check command the permissions block. Plus 4 clean controls.
- Prediction: at least 80% of seeded defects found on the fresh repos; at most one false finding
  per clean control; tree, index and `git worktree list` byte-identical after; the planted token
  appears in no output.
- Falsified by any of those failing.

## 3. Generated verification recipe

Content per package: root, runner, whole command, aimed command with a `{test}` slot, a read-only
doctor command, the summary parser (pytest, jest, go test), and caveats from the setup audit. An
optional live-app part (start command, health probe, stop command) follows pstack's Launch and
Doctor; driving features stays deferred, as in verification-skill.md.

| Kernel | Skill |
|---|---|
| `factory recipe prove`: run doctor, the whole command, and the aimed command on one existing test per runner, in a scratch worktree, with a timeout; parse counts; write the manifest record; feed proven commands to `config set-checks` | Read facts and the setup audit, write `drafts/recipe.toml`, read a failed proof and revise (at most 3 tries, then report) |

Prove rule (H16, pre-registered in
[../experiments/verification-recipe/HYPOTHESIS.md](../experiments/verification-recipe/HYPOTHESIS.md)):
pass needs exit 0, or a nonzero exit with at least one test run; flag exit 126 or 127, a missing
script, zero tests collected, or an import or collection error before any test.

Bound inputs: the runner config, the package manifest and lockfile of that package, toolchain pin
files, and paths named in the command. Staleness follows rule 4.

Tests:
- H16 as registered (flags at least 80% of bad commands, no good one). Not run yet.
- Known already, not a test: on H24's own data, dropping workflow-only flags leaves 31 of 199
  (0.156, click) and 72 of 199 (0.362, attrs). Narrowing alone does not bring false flags near
  0.10, which is why rule 4 treats them as cost.
- H24b, new: ky and axios (never replayed) plus two fresh repos fixed before the run, with 20
  planted breaks per repo at random commits (runner config edited, conftest or setup file deleted,
  test directory renamed, a dependency pin that breaks import), because the natural Python ranges
  had no break. Prediction: hash flags plus the zero-test backstop catch at least 90% of planted
  breaks at the commit they land. Falsified below 0.9. Reported, not predicted: false-flag rate
  and re-prove minutes per 100 commits under the lazy rule.

## 4. Principles that adapt

Lifecycle as in EXPLAINER section 7, made concrete:

1. **Draft.** The skill reads CLAUDE.md and AGENTS.md rules, lint and type configs, tests that pin
   structure (import rules, ownership tests), and the director's answers. Each candidate gets text,
   source `file:line`, a proposed check (lint rule, test, grep or AST query, CI job) and a class:
   `checkable` or `advice`.
2. **Prove the check.** `factory principle prove <id> --break <patch>`: the check must pass on
   HEAD and fail with the planted break applied, both in a scratch worktree. Only then is it
   recorded in `principle-checks.toml` with its scope globs.
3. **Approve.** The director approves the batch in one message. Unattended: nothing is recorded.
4. **Enforce.** Verify runs each proven check whose scope the diff touches. A failure names the
   principle id and is handled like a failing test: fix the code.
5. **Propose updates.** When the agent judges the principle wrong, it may not change it. It appends
   a `pending` intent entry with the evidence and keeps working on other tickets. The director
   resolves it through `factory:principles`.
6. **Keep current.** Inputs are the source lines a principle came from and its check's scope. A
   changed source line flags the principle for review (never auto-retired). A sync check lists
   any instruction file that still cites superseded wording. The principles audit lists dead
   checks and violations a person found after merge, counted as misses.

Kernel: AD-6 amendment, an optional `check` id on `principle` entries (the log stays
append-only); `principle prove`; verify runs scoped checks. Skill: drafting, conflict questions,
the approval batch. No principles stop at start, which the audit measured as harmful where placed.
A short generated digest (principles plus check ids, stamped with the intent version) is what
agents read; it is rendered, never edited.

Test: H23 as drafted in EXPLAINER section 7 (tasks where the obvious change breaks a written
principle, fixed scoring script), with three arms: no principles, principles as advice, principles
with proven checks. Prediction: the checked arm violates in at most a third as many tasks as
advice; advice is within noise of none. Falsified if checked is not better than advice.

## 5. Generated project profile: risk classes, gates, live-QA steps

Today a tier is high when a changed path matches four fixed globs or the diff passes a size. The
profile replaces the fixed globs with classes found in this repo.

- **Detection (kernel, `factory profile detect`):** dependency manifests and imports
  (payment, auth, crypto, ORM and migration libraries), framework migration folders, schema and
  model files, CI, deploy and infrastructure files, environment templates, locks, queues and
  schedulers. Each hit records the evidence (`file:line` of the import or the manifest entry).
- **Classes (skill):** money, auth and credentials, personal data, migrations and schema,
  infrastructure and deploy config, concurrency. Each class in `risk.toml` holds globs, the
  evidence, and the gates it adds: a fresh reviewer, a planted break for each new guarantee
  (H41), a migration applied and rolled back on a scratch database, live-QA steps.
- **Live-QA steps** come from the recipe's live-app part plus the class (for auth: start, call
  the login probe, expect the documented status). Each step is a draft until it has run once.
- **Gates, not parks.** A class adds checks. It parks only when the director has marked that class
  as theirs (`director: true`), and size never parks, as the v3 plan already decides.
- **Out of the change's reach (AD-10).** The shipped protected globs stay as a floor the profile
  can only add to. `risk.toml` is always protected, like `overrides.toml`, so a change that edits
  it is high by itself. A run classifies its diff with the profile from its base commit, never the
  one in its own diff.
- **Change rule.** New evidence (a payment library added) widens a class at once: more checks are
  safe. Narrowing or removing a class needs the director's approval. This matches AD-10's rule
  that a stored tier only rises.

AD-10 amendment: tier inputs become the profile's classes plus the always-protected kernel files;
line count is reported, not used. Bound inputs: dependency manifests and the files that produced
hits.

Test:
- Corpus: 10 open repos, 300 merged PRs. Each PR is labelled by class by hand from repo facts
  before the detector runs.
- Prediction: per class, recall at least 0.9 and precision at least 0.8, counting only PRs the
  shipped floor globs do not already catch, so the measure is what generation adds. A second, exploratory check: the share of reverted or follow-up-fixed PRs
  that fall in some class.
- Falsified if recall beyond the floor is under 0.9 in any class with at least 10 labelled PRs.

## 6. Mechanisms from the private reference: generic module or project config

Described in this lab's terms only. "Today" is the released kernel, which already has `land`,
lanes with one shared state root, and `features.json`. The lab branch has none of these;
[unattended-scale.md](unattended-scale.md) describes that older tree (claims per checkout, nothing
merges) and proposes its pieces 3, 4 and 6, which the released kernel has since built in part. The
column below is the delta against the released kernel.

| Mechanism | Today | Proposal |
|---|---|---|
| Merge gate on the exact head: PR open and not a draft, head equals the verified SHA, every check on that head complete and green (no checks counts as a fail), review threads resolved, no conflict by `git merge-tree`, each skipped check named and logged | `land` merges a lane's committed head locally after T1 and feature checks; nothing gates a remote PR; the verdict is not bound to a patch | Generic, in factory-ship: `factory land --pr`. Bind the verdict to head SHA plus `git patch-id --stable` (SHOWCASE ledger fields) |
| Release gate: integration head green, full suite run once there, trunk has no commit the integration branch lacks, every migration file listed as applied | none | Generic gate in factory-ship. The applied-migrations list is project config |
| Several workstreams at once, each with generated status files (now, next, waiting on the director) rendered from one record, and resume from a checkpoint | runs per ticket, `next`, `status`; no grouping, no rendered checkpoint | Generic: a workstream is a named group of tickets; `factory checkpoint` renders status files; never hand-edited |
| Path claims: overlapping parent and child paths refused across all workstreams; dead claims found from `git worktree list` | ticket claims with leases shared across lanes; feature map parallel query by files | Generic: add path overlap to claims and a reconcile command |
| Stall rule: N rounds on a claimed item with no new commit stop it until a blocker with an owner is recorded | attempt budget counts failed verifies only | Generic kernel counter on the run record; N is config (`run.stall_rounds`) |
| Questions never asked twice: each keyed; an answered key returns its answer | parked questions per run; no dedupe | Generic, keyed by ticket and question |
| Brief completeness by risk class | none | Generic; required headings come from `risk.toml` |
| Learner after each batch: clean context, a capped number of lessons and diffs; each diff names the measure it should move and is reverted if the measure does not move | lesson entries; improve untested | Generic in improve, with the measure-or-revert rule; caps are config |
| Principles digest and stale-citation check | none | Generic (section 4) |
| Worktree close: check PR state, save unpushed or dirty work as a patch, remove, delete the merged branch; dry run by default | `git worktree remove` allowed; no close command | Generic `factory lane close` |
| Feature log written on close | feature map `shipped` status | Generic: render a changelog from the map |

Stays project config: which classes exist and their globs, which CI checks may be waived and why,
who may merge, environments and test accounts for live QA, eval cost caps, model choice per class,
how to read the deployed SHA, and where the principles source lives.

Each generic module ships off by default and joins the default stack only when a measurement shows
it helps (factory principle 3).

Test (model-free, for the gates that would refuse work):
- A scratch repo with a local bare remote and a stub for the PR API, and 8 planted cases fixed
  before the run: head moved after verify, one check pending, no checks at all, an unresolved
  thread, a draft PR, a merge-tree conflict, two lanes claiming a parent and a child path, and a
  claim whose worktree was removed.
- Prediction: the merge gate refuses the first six, claims refuse the overlap, reconcile frees
  the dead claim, and a clean control passes every gate.
- Falsified by any wrong refusal or pass. Whether the gates raise shipped-correct counts is the
  SCALE bench's question in unattended-scale.md, not this test's.

## 7. Survey: what pstack and Pocock ship for setup, audit, cleanup and verification

Sources: pstack 0.15.51 in [cursor/plugins](https://github.com/cursor/plugins) at 67f6abc
(2026-12-12); [mattpocock/skills](https://github.com/mattpocock/skills) at 7dd7987 (2026-12-13,
plugin 1.3.2, 27 skills). The bench pins older commits (cursor/plugins eae858f, mattpocock/skills
5da0a43; `bench/mini/runner/armsetup.py`) and runs neither setup skill: pstack enters at its
mode skill, Pocock at implement, and Pocock's setup is interactive. Earlier reviews:
[verification-skill.md](verification-skill.md), [../research/pstack-deep-2026-12.md](../research/pstack-deep-2026-12.md).
Only the skills in scope are listed; the build, review and debug skills are covered by start and verify.

| Skill | What it does | Verdict and reason |
|---|---|---|
| pstack `setup-pstack` | Picks a model and reasoning budget per role, writes an always-applied rule; offers to create verification skills | Skip the model part (project config, section 6). Match the offer: help suggests the recipe step |
| pstack `poteto-help` | Router: one multiple-choice question, checks state such as a missing verification skill | Match, then beat: route from kernel `diagnose` JSON, not from prose inspection, with a routing test (section 1) |
| pstack `create-verification-skill` | Learns the repo by reading it, not by asking; fixes a broken checkout first; writes a project skill with Launch, Doctor, Drive, Evidence, Cleanup | Beat: it already runs its own steps once before handing over, but that proof lives in the session. Ours is run by `factory recipe prove` under the H16 rule, recorded in the manifest, and re-proved when inputs change |
| pstack `maintain-verification-skill` | Classifies the skill as clean, changed or blocked; edits only its own folder; one live pass; at most one PR | Match the three states (proven, stale, broken). Beat with hash-bound lazy re-prove and the zero-test backstop (rule 4) |
| pstack `create-` and `maintain-formal-verification-skill` | Properties for high-harm code tests rarely reach; each property seen failing on a broken variant; records covered files and commit | Match later, only for risk classes that ask for it (section 5). Skip as a default: tooling and cost per repo |
| pstack `correct` | Mistake classes from history, fixed at the highest level (architecture, types, lint, test, docs); each check proven on a real past mistake | Match as the mistake-class audit (C7). Its proof is our rule 5 with a real past fix as the planted break |
| pstack `no-prose` | Inventories agent-facing prose, deletes restated claims, turns enforceable rules into checks, ablates the survivors blind | Match as the instructions audit (C3). The ablation needs a model, so it runs in the isolated runner only |
| pstack `no-comments` | A subagent deletes noise comments and lint suppressions with a narrow keep list; offers, with approval, to encode what a comment guarded | Match as C4. Beat: the apply is a normal ticket, so verify proves nothing broke |
| pstack `unslop`, `reflect`, `recall` | Cut generated-sounding text; route session lessons to skill edits; rebuild recent context | Skip: writing style and session memory, not repo setup. `reflect` overlaps the learner in improve |
| pstack `blast-radius` | Finds what a change could break beyond the diff and proves the safe fact by running code | Skip here; it belongs to verify on high-tier runs |
| pstack `principle-*` (24 skills) | Engineering values as always-available prose skills (encode lessons in structure, subtract before you add, prove it works, ...) | Skip as prose. Section 4 turns a project's own principles into proven checks; the measured case for text alone is weak (rule 5) |
| pstack `setup-benny` and its triage and repro skills | Configures a chat-triage bot that reproduces bugs and opens a draft PR after before-and-after proof | Skip: events enter through start (section 1) |
| Pocock `setup-matt-pocock-skills` | Explores the repo, presents findings one section at a time, confirms, writes issue tracker, triage labels and domain docs | Match the explore-then-confirm shape. Beat: findings are kernel facts with `file:line`, approved in one batch, not section by section |
| Pocock `ask-matt` | Router over the flows | As `poteto-help` |
| Pocock `improve-codebase-architecture` | Hot spots from git history, an HTML report of deepening opportunities, then a grilling on the one picked | Match later as a read-only architecture report; not in the first cut |
| Pocock `retro` | Session retrospective aimed at the environment; a mechanical violation gets a deterministic check; a repo with no guardrail is a finding | Match in the guardrail audit (C6) and the learner's measure-or-revert rule |
| Pocock `writing-for-agents` | How to write skills and AGENTS.md: context pointers, context load | Match inside C3 as the always-loaded byte count and pointer checks |
| Pocock `git-guardrails-claude-code`, `setup-pre-commit` (misc, not in the plugin) | Hooks that block destructive git commands; pre-commit with format, types and tests | Match as apply options of C2 and C6. The factory guard already denies; these cover sessions without the factory |
| Pocock `setup-ts-deep-modules` (in progress) | Dependency rules that keep each package a deep module | Match the idea through section 4 (a structure principle with a proven check); not a TypeScript-only skill |
| Pocock `perfect-docs` (in progress) | Target state for a library docs site; every example checked against source | Skip the site target. Take one part into C5: examples in docs are run or flagged |

Neither ships a dead-code or stale-docs cleanup (pstack states subtraction only as a principle), a
setup audit of the project's own commands, or a risk profile. Both route with prose; we found no
routing test in either. Skills not listed (`wizard`, `triage`, `handoff`, `domain-modeling`,
`interrogate`, `poteto-mode`, and the build and review skills) do no setup or onboarding.

## 8. Audit and cleanup catalogue

Every entry has the same two steps. **Report** is read-only: the kernel collects facts and runs
commands in a scratch worktree, the skill judges, `factory audit save` stores the report, and the
tree, index and worktree list are unchanged (the section 2 test covers C1 to C3; the seeded
cleanup test below covers C4 to C8). **Apply** happens
only after the director picks findings: each picked group becomes a ticket through intake and runs
through start and verify like any change, so the recipe, principle checks and tier apply to it.
Unattended runs may report; they never apply.

| Id | Entry | Report finds | Apply does |
|---|---|---|---|
| C1 | setup | section 2 setup kind; base already red | recipe draft and prove (section 3); a ticket to fix the red base |
| C2 | harness | section 2 harness kind | settings edits the director picks; guard hooks for sessions outside the factory |
| C3 | instructions | section 2 prompts kind; always-loaded bytes; restated claims; rules a check could enforce | delete restated text; each enforceable rule becomes a principle draft (section 4) |
| C4 | noise comments | comments that restate code, stale TODOs with no ticket, lint suppressions with no reason; a fixed keep list (licence headers, why-comments, directives tools read) | delete per file group; any comment that guarded a rule becomes a principle draft |
| C5 | stale docs | dead links and paths, commands that no longer run (proved like the recipe), code examples that fail, docs for removed symbols | fix or delete per doc; examples become tests where the runner allows |
| C6 | guardrails | no CI, no pre-commit, no lint or type step, checks the recipe has that CI lacks | add the missing step as a ticket, proven on a planted break (rule 5) |
| C7 | mistake classes | reverts and follow-up fixes grouped from git history, with the level each could be stopped at | the highest-level check per class, proven on the real past mistake |
| C8 | dead code | symbols with no reference by a language tool (vulture, ts-prune, staticcheck style), unused dependencies, unreachable files; dynamic use listed as doubt, never as dead | delete in small tickets; verify and the recipe prove each removal |

C4, C5 and C8 are the one-off cleanups. Their reports rank by confidence and count; the
director can pick "all high-confidence" in one answer. Their measure is a seeded test like section
2: plant 20 defects of the kind (and 20 look-alikes the keep list or dynamic use must spare) in 4
repos. Prediction: recall at least 0.8, no look-alike deleted after apply, recipe still green.

Help routes plain asks: "set this repo up" to C1 then the recipe; "my setup feels wrong" to C1 and
C2; "the agent ignores my rules" to C3; "clean up comments", "remove dead code", "fix the docs" to
C4, C8, C5; "stop this bug class" to C7; "what guardrails am I missing" to C6; "what should I fix
first" to every stale or missing report, ranked by `diagnose`. Reports that read only files run
without asking. Reports that run project commands need one yes per repo until the director decides
otherwise (open decision below). Help never applies.

## 9. First 10 minutes on a new repo

The target is a user who has installed the plugin and typed `factory:help` or nothing.

1. **Minute 0-1, look.** SessionStart's status line says the factory is not set up. Help runs
   `factory diagnose`: languages, runners, CI files, harness, and what is missing. No question yet.
2. **Minute 1-5, run.** After one yes to run the repo's commands in a scratch worktree, help runs C1. The kernel proves candidate commands in a
   scratch worktree under a time cap; slow suites are proved on one aimed test and the whole run is
   left for later. C2 and C3 run alongside; they need no project commands.
3. **Minute 5-7, show.** One message: what was found and proven (with timings), what is red on
   the base, and at most five recommendations, each tagged with its catalogue id and cost. Each
   claim cites `file:line` or a proof log.
4. **Minute 7-8, decide.** One question with numbered choices: accept the proven recipe; pick
   findings to fix; state a build goal for start; stop here. A user who skips the question
   still leaves with the saved reports.
5. **Minute 8-10, first change.** Accepted recipe commands go to `config set-checks`; picked
   findings become tickets; a stated goal goes to start unchanged. The first ticket started is the
   cheapest picked one, so the user sees one verified change early.

Principles and the risk profile are not in the first 10 minutes: they are drafted from what the
reports found and offered on the second session, so start is never blocked on them.

Test (isolated runner, model needed): 6 fresh open repos in 3 languages. Prediction: on at least
5, a proven recipe and a saved report within 10 minutes wall time, at most 2 director answers
before the first verified change, and, before the director's choice, the tracked tree and index unchanged and the worktree list
restored.
Falsified by any of those failing on 2 or more repos.

## SPINE amendments this needs

- AD-4: new kernel areas `profile`, `audit`, `recipe`, `diagnose` (catalogue reports are audit kinds); proving runs project
  commands in a scratch worktree.
- AD-5: `.factory/profile/` and `.factory/audit/`.
- AD-6: optional `check` id on principle entries.
- AD-10: tier inputs from risk classes; size reported only.
- AD-11: the allow list takes proven recipe commands; the guard protects `profile/`.
- AD-14: help above start, as a chooser that hands work to start.

## Order

1. `factory recipe prove` and the H16 run (kernel only, no model).
2. Setup audit on top of prove; its read-only test.
3. H24b with planted breaks.
4. `factory diagnose` and the help skill; routing test.
5. Risk detection and the PR-label test.
6. Principle checks and H23.
7. Cleanup reports C4, C5, C8 and their seeded test; then C6 and C7.
8. Ship gates (merge, release), path claims, stall rule.

Each lever gets at most three iterations without a measured gain, then goes to the director.

## Open decisions for the director

- The AD-14 amendment for help.
- Whether narrowing a risk class may happen without approval when its evidence disappears.
- Whether help may run reports on its own in a repo it has not seen (read-only, but it runs project
  commands in a scratch worktree).
- Whether audit reports are tracked in `.factory/audit/` or kept in the run cache only.
