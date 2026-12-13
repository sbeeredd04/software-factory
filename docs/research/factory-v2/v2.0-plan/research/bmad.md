# BMad Method for Factory v2: the loop, unattended runs, sync, keep/drop, ledger sync

Research note, 2026-12-04. Read-only study. It builds on `v2plan/CONTEXT.md` and on stream 09
(`V/docs/research/factory-v2/sources/09-intent-drift-bmad.md`, fetched 2026-11-27, which covers v6.12 and
the v7 preview from docs and README level). This note adds four things that stream 09 does not have:
- the installed skill files, line by line;
- the exact orchestrator contract;
- the sync mechanics;
- an upstream delta.

Every bullet is marked **F** (fact, cited) or **I** (inference, mine). "unverified" means no source settles it.

## 0. Versions, paths, citation keys

**Path keys used below**
- **F** `S/` is `<v1 checkout>/.claude/skills/`. This is the main checkout, on branch `codex/post-publication-docs`. The v2 worktree has no `.claude/`.
- **F** `B/` is `<v1 checkout>/_bmad/`. It holds the runtime scripts `B/method/scripts/tickets.py` (1891 lines) and `B/scripts/memlog.py`.
- **F** `V/` is the repository root of this checkout, on branch `feat/factory-v2` at commit c730c15.
- **F** `UP/` is `https://github.com/bmad-code-org/BMAD-METHOD/blob/c978bf8/`. That is upstream main at commit c978bf8, 2026-12-04T00:54Z, read with `gh api`.

**Versions**
- **F** The installed method module is `6.13.0-next` (`S/bmod-method/bmod.toml`).
- **F** The older installer modules are 6.12.4 (`B/_config/manifest.yaml:2`).
- **F** The factory pins "v7 preview 6.13.0-next" (`V/docs/factory-v2/SPINE.md:402`).
- **F** Upstream main is `7.2.0` (`UP/skills/method/bmod-method/bmod.toml`).
- **I** Sections 1-3 describe what is **installed**. Upstream-only behaviour is kept in §6, so the two are never mixed.

**The install is local and untracked**
- **F** `_bmad/`, `_bmad-output/`, `.claude/skills/bmad-*/`, `bmad/` and `bmod-*/` are all git-excluded in the main checkout (`.git/info/exclude:12-16`, confirmed with `git check-ignore -v`).
- **F** The factory's own BMad initiative is therefore also local-only: `_bmad-output/initiative-factory-v2-core/` holds `initiative-factory-v2-core.md`, a 62-line `.memlog.md` and `architecture-factory-v2-core/`.
- **F** Yet the binding spine cites that file in `sources:` (`V/docs/factory-v2/SPINE.md:12`). `git ls-tree origin/feat/factory-v2` has 0 `_bmad-output` paths.

**How workflows run**
- **F** Every workflow skill is a stub. It runs `uv run --no-cache {project-root}/_bmad/scripts/render_skill.py`, which renders Jinja from `customize.toml` (`S/bmad-qa-generate-e2e-tests/SKILL.md:11-17`).
- **I** Every BMad step therefore costs one extra `uv` round-trip, plus reading the rendered workflow.

## 1. The BMad loop end to end, and the file each step writes

**Method rules (F)**
- "The ticket is the spec" (`S/bmod-method/help/help.md:9`).
- The four phases are not a mandatory sequence (`help.md:13`).
- "Project size decides how many build sessions… Stakes decide how heavy the planning gets" (`help.md:15`).
- "After a change, work resumes at the earliest affected step; unaffected work is not replayed" (`help.md:91`).
- Complete means "the intent is satisfied, its chosen checks pass, and no chosen review leaves material" findings (`help.md:92`).

**Tree layout (F)** (`S/bmod-method/help/ticketing-and-epics.md:5-21`)
- The root is `{output_folder}/initiative-<slug>/`. It holds `initiative-<slug>.md`, `.memlog.md` and the companion run folders.
- `tickets/tickets.toml` lists the epics.
- Each epic lives at `tickets/epic-<slug>/`, holding `epic-<slug>.md` and `epic-<slug>-retrospective.md`. Its own `tickets/` folder holds `tickets.toml` (the entries) and the `*-plan.md` files.
- `{output_folder}/backlog/` holds standalone work.
- `output_folder` defaults to `_bmad-output` (`help/ticketing-setup.md:9`). The active initiative is set in `_bmad/custom/config.user.toml` (`S/bmad/references/initiative.md:3,8`).

| # | Step (skill) | Writes (F) | Notes (F unless marked) |
|---|---|---|---|
| 1 | Idea: `bmad-forge-idea` | `{output_folder}/{active_initiative}/forge-<slug>/.memlog.md`, plus `forge-<slug>.md` only when Hardened, plus `forge-report.html` always (`S/bmad-forge-idea/SKILL.md:61-62,106,110`; `customize.toml:34,40`) | Asks one question at a time, with personas (`SKILL.md:16,94-98`). Memlog types are decision, assumption, crack, kill, direction, lock and note (`:83`). Exits are Hardened, Killed or Clearer (`:104-108`). The forged idea goes to Sofia (`:106`). |
| 1b | Critique any draft: `bmad-advanced-elicitation` | Session folder: `round-<r>-push-<n>-<method>.md` and a report (`S/bmad-advanced-elicitation/SKILL.md:13,41,51`) | Cold-reader subagents each get a 5-part brief (`:29-37`). "Nothing in the target changes until the user accepts" (`:47`). |
| 2 | Brief, PRFAQ or BRD: Mary (`bmad-agent-analyst`) | `brief-<slug>/brief-<slug>.md`, `prfaq-…`, `brd-…` (`help.md:120`) | Optional input, "never a prerequisite" (`help/planning-skills.md:14`). |
| 3 | PRD and similar: John (`bmad-agent-pm`) | `<id>-<slug>/<id>-<slug>.md`, for example `prd-<slug>/prd-<slug>.md` (`help.md:123`; `planning-skills.md:16`) | "Once the user agrees, either can go to `bmad-build-auto`" (`planning-skills.md:12`). |
| 4 | UX: `bmad-ux` | `ux-<slug>/DESIGN.md`, `EXPERIENCE.md`, `ux-<slug>.md` (`help.md:124`) | Adopted into the ticket as References lines (`planning-skills.md:23`). |
| 5 | Spec: Sofia (`bmad-agent-po` SPEC) | `initiative-<slug>.md` Requirements and Constraints, plus `.memlog.md` (`help.md:122`; `planning-skills.md:9`) | Lines look like `R1 (FR-2, FR-5)` (`S/bmad-agent-po/references/spec.md:29`). The memlog is append-only and written through `memlog.py` (`spec.md:15-22`). |
| 6 | Architecture: `bmad-architecture` | `architecture-<slug>/architecture-<slug>.md` (`help.md:125`) | Invariants only, as `AD-n` with Binds, Prevents and Rule (`S/bmad-architecture/SKILL.md:76`). Coaching is the default path (`:21`). Sofia adopts it as a companion (`:81`). |
| 7 | Slice into epics: Sofia | Initiative `tickets/tickets.toml` `[[epic]]`, and thin `epic-<slug>.md` files with `refined: false` (`planning-skills.md:40`; `references/slice.md:53`) | Every epic delivers to production, platform baseline first. The tracer bullet is recorded as a dated `Decision:` line (`slice.md:98`). |
| 8 | Refine an epic: Sofia | Epic Requirements and `refined: true` (`planning-skills.md:42`) | For each open point: settle it now, spike it, or leave it to the stories. |
| 9 | Plan stories: Sofia | Epic `tickets/tickets.toml` `[[entry]]` with `id, type, title, description, verify, covers, after, hitl, risk` and optionally `plan_checkpoint/done_checkpoint` (`S/bmad-agent-po/assets/tickets-template.toml:4-36`) | "No status here: the plan carries `status`" (`:4`). "Done is one runnable check" (`slice.md:80`). |
| 9b | Leaf file (optional) | `story-<slug>.md`, written only when refined, reviewed or published (`ticketing-setup.md:8,34`) | Template: `S/bmad-agent-po/assets/ticket-template.md` (frontmatter `:2-16`). A story gets only `Verify:`, or Given/When/Then lines naming R ids (`:33-39`). |
| 10 | Build: `bmad-build` (attended) or `bmad-build-auto` | `<type>-<slug>-plan.md` beside `tickets.toml` (or `plan-<slug>.md`), plus `deferred-work.md` (`help.md:127-128`). Code is committed locally. | The plan owns status: `draft…built` (`S/bmad-build-auto/plan-template.md:6`). Attended build halts at checkpoints (`S/bmad-build/workflow.md:71,80`). |
| 11 | Code review: `bmad-code-review` | A `### {date}` block under the plan's `## Code Review` section. Defers also go to `{initiative_folder}/deferred-work.md` (`S/bmad-code-review/step-05-present.md:2,31,42`). | "Never change a plan's `status`" (`:10`). |
| 12 | E2E tests: `bmad-qa-generate-e2e-tests` | Tests only. "Do not write a summary file" (`S/bmad-qa-generate-e2e-tests/workflow.md:70`). | Halts for user confirmation of scenarios (`:36`). A found bug is kept as an expected failure; "Never weaken an assertion" (`:64`). No retries for flakes (`:66`). |
| 13 | Done | `tickets.py mark <ref> done` writes the plan's status (`help/unattended-builds.md:22`) | Only "the user or an orchestrator" marks done (`ticketing-and-epics.md:27`). |
| 14 | Retro: `bmad-retrospective` | `epic-<slug>-retrospective.md`, plus approved `adr-<slug>.md` files (`help.md:133`) | Machine frontmatter is `verdict: accepted \| accepted-with-open-items \| rejected` (`S/bmad-retrospective/references/retro-document.md:9-21`). |
| 15 | Close the epic: Sofia | Container `status`. Closure checks "Done when … against implementation evidence, not child status" (`S/bmad-agent-po/references/validate-checks.md:63`). | Run the retro before closing (`help/artifact-lifetime.md:5`). |
| any | Agent rules: `bmad-project-context` | An `AGENTS.md` block `<!-- bmad:context -->` with the provenance line "Verified <date> against <sha>" (`S/bmad-project-context/references/template.md:17-18`) | "the user approves every write" (`SKILL.md:10`). "Never commit" (`:76`). |

**Who reviews what (F)** (`help.md:139-144`)
- In-build review is done by agents.
- `bmad-walkthrough` is human-guided.
- The retro proposes actions only.

**Writers and sign-offs (F)**
- Each document has one owning skill (`help/working-in-an-organization.md:22-33`).
- There are five sign-off moments: the PRFAQ verdict, PRD validation, spine review, PO planning approval and the retro verdict (`:47-55`).

**I** For the factory, the load-bearing chain is steps 5 → 9 → 10 → 13 → 14. Steps 1-4 and 6 are optional inputs that Sofia distills into R lines. Everything downstream reads the ticket rather than the PRD (`help.md:9`).

## 2. How `bmad-build-auto` runs unattended and reports status

### 2.1 Run model (all F)

**Scope**
- One invocation handles one ticket. It "never asks a question" (`help/unattended-builds.md:7`).
- "never read another entry, and never advance to a different ticket" (`S/bmad-build-auto/step-01-clarify-and-route.md:31`).
- It never picks work. With no input it halts `unclear intent` (`unattended-builds.md:9`; `step-01:29`).
- "bmad-loop … does not dispatch from the ticket tree yet" (`unattended-builds.md:9`).

**Inputs** (`unattended-builds.md:14-17`)
- A ticket ref named as a ticket, resolved via `tickets.py find`.
- A ticket file, free text, an intent file, or an earlier plan.
- "Halt after planning." stops at `ready-for-dev`.

**Context**
- It reads the story file or the entry, plus the epic file.
- It never writes a ticket file (`step-01:35-38`; `unattended-builds.md:14`).

**Preconditions**
- Subagents are mandatory. "Never run a subagent in the background … there is no event loop to resume a yielded turn" (`S/bmad-build-auto/workflow.md:37-39`).
- A clean tree, a fitting branch and writable git metadata (`step-01:60`). `NO_VCS` is tolerated (`step-03-implement.md:19`).

**Plan** (`step-02-plan.md`)
- Risk is scored, never below the ticket's (`:14`).
- "Multiple defensible readings … with nothing in the intent to select between them" means an intent gap and a HALT (`:29`).
- A plan over 1600 tokens gets an `oversized` warning (`:30`). The plan target is 900-1300 tokens (`plan-template.md:21`).
- There is a Ready-for-Development gate (`workflow.md:41-53`; `step-02:37`).

**Route** (`customize.toml:33-41`)
- `auto` picks `oneshot` for changes of 100 lines or fewer, otherwise `full`.
- `full` hands implementation to a subagent through `implementation_handoff` (`:56`).

**Implement** (`step-03`)
- `baseline_revision` is recorded before any change (`:19`).
- The diff since baseline goes to a temp file, then the plan's Verification runs. A failure blocks the run (`:53-55`).
- The **Matrix Test Audit** requires every I/O & Edge-Case Matrix row to be covered by a test that ran and passed (`:57-59`).

**Review** (`step-04-review.md`)
- Reviewers run "at the same model capability" (`:13`). The default is `quick`, one lens (`customize.toml:68,78-88`).
- `thorough` adds four lenses: blind-hunter with a finding floor, edge-case-hunter, verification-gap and intent-alignment (`:92-155`).
- Triage routes (`:92-94`):
  - `intent_gap`: "Do not infer intent unless there is exactly one possible reading".
  - `bad_plan`.
  - `patch`.
  - `defer` and `reject`.
- Cascade (`:105-107`):
  - On `intent_gap`, the run saves a `.patch`, reverts, and blocks.
  - On `bad_plan`, it records KEEP notes, amends the plan outside `<intent-contract>`, and re-implements.
  - More than 5 loops blocks the run.
- The plan is "testimony, not evidence" (`references/claims-check.md:5`).

**Finalize** (`step-04:167-174`)
- Status becomes `built` (or stays `done` on a follow-up pass).
- Remaining files are committed locally and the clean tree is verified. If anything is still dirty, the run blocks with "finalization left repository dirty".
- It never pushes (`unattended-builds.md:59`).

### 2.2 Status channel to an orchestrator (all F)

**Primary record: the plan frontmatter** (`plan-template.md:1-18`)
- `status`: draft, ready-for-dev, in-progress, in-review, built, done, blocked or dropped.
- `baseline_revision`, `risk`, `review` and `lenses_ran`.
- `review_loop_iteration` and `followup_review_recommended`.
- `warnings` and `deferred`.
- "Chat output is not proof of success" (`unattended-builds.md:54`).

**Blocked runs**
- The HALT protocol runs `tickets.py mark {ticket_args} blocked --blocked <cond>`, which writes `blocked_at` and `blocked_reason` into the plan. It then appends `## Auto Run Result` (`workflow.md:11-33`).
- With no plan, it writes `bmad-build-auto-result-<slug>.md` (`unattended-builds.md:35`).
- Blocked reasons. `unattended-builds.md:37-44` summarises them; the complete installed list, by grep of `S/bmad-build-auto` for each condition string:
  - `unclear intent` (`step-01-clarify-and-route.md:29`); `ticket not resolved` (`:18`); `blocked plan supplied`, `dropped plan supplied` (`:24-25`; `workflow.md:11`); `version-control metadata not writable` (`step-01:60`);
  - `no subagents` (`workflow.md:37`);
  - `intent gap` (`step-02-plan.md:29`, `step-03-implement.md:30`, `step-04-review.md:106`); `plan file disappeared before implementation` (`step-02:36`); `plan failed ready-for-development standard` (`step-02:38`);
  - `missing plan_file before implementation` (`step-03:13`); `handoff conflicts with plan` (`step-03:36`); `implementation verification failed` (`step-03:55`); `matrix ambiguity` and `matrix test audit failed` (`step-03:59`);
  - `review repair loop exceeded 5 iterations (non-convergence)` (`step-04:105`); `patch verification failed` (`step-04:132`); `finalization left repository dirty` (`step-04:174`).
- That is 17 conditions, all installed. The Matrix Test Audit line also says "never edit the expectation to match the code: fix the code" (`step-03-implement.md:59`).
- Completion hook: `on_complete` (`customize.toml:49`, empty by default) is rendered at the end of the HALT protocol (`workflow.md:33`). It is the one customisation point that runs when a run ends, so an orchestrator can use it to emit a status event.
- A blocked plan keeps its first reason. Retry with `tickets.py mark <ref> <status>` (`:46`).
- An intent-gap patch is recovered with `git apply`, then status `in-review` and a re-dispatch (`:50`).

**Resuming**
- Resume is keyed on the plan status: `draft` plans, `ready-for-dev` and `in-progress` implement, `in-review` reviews, `built` and `done` get a fresh follow-up review, and `blocked` halts (`unattended-builds.md:25-31`).

**Board query (installed `tickets.py`)**
- Subcommands: `next, status, find, pull, mark, mirror, move` (`B/method/scripts/tickets.py:1821-1873`).
- Each call prints JSON. Exit codes: 2 is a store refusal, 1 is an error (`:1878-1883`).
- `status` reports `drift` (leaf vs entry `after`/`hitl` only, `:530-536`), `unpinned_after`, `undeclared_after` and `order_conflict` (`S/bmad-agent-po/references/board.md:11-24`).

**Orchestrator duties that BMad leaves to the orchestrator (F)**
- Choose the ticket. `tickets.py next` lists ready ones.
- Honour `plan_checkpoint`/`done_checkpoint`: "the run itself never reads" them (`unattended-builds.md:17`; `board.md:44`).
- Mark done (`board.md:50`).
- File deferred findings: "Nothing files them" (`unattended-builds.md:57`).
- Gate review depth on `risk`: "BMad ships no such process" (`:56`).
- Push and open the PR. The attended build only *offers* a PR (`S/bmad-build/step-05-present.md:9,33`).
- Run the retro headless as `-H <epic>`, "the stable orchestrator-facing interface" (`S/bmad-retrospective/workflow.md:17`). Gate the next epic on its `verdict` frontmatter (`retro-document.md:9`).
- A machine verdict is `rejected` whenever any ticket is unfinished (`references/acceptance-verdict.md:42,48,56`).

### 2.3 Inferences on fit with the factory

**Matches**
- **I** The synchronous-subagent rule (`workflow.md:39`) addresses one observed HARD-51 failure: factory sessions ended with background work still running (`CONTEXT.md:41`). It is the cheapest piece to copy.
- **I** The "plan frontmatter is the status, chat is not proof" design matches the factory's run records (`V/docs/factory-v2/SPINE.md:124,180`, AD-5 `runs/<id>.json`).

**Not independent**
- **I** The implementer writes its own tests and Verification. The matrix rows come from the same plan.
- **I** Reviewers are same-capability subagents reading the diff.
- **I** None of this meets paper A6 "independent oracles" (`V/docs/research/factory-v2/paper/01-model.md:70`).
- **F** Every review lens runs in a fresh subagent: quick, blind-hunter, edge-case-hunter and verification-gap each "Launch a context-free subagent" (`customize.toml:82,96,115,131`), and intent-alignment is told it has "no other context about how this change was produced" (`:145-147`). Edge-case-hunter also gets `{claims_file}` (`:119`). The implementation handoff is likewise a subagent "with no prior conversation context" (`:57`).
- **I** That is context isolation, not oracle independence: the lenses read the implementer's diff and plan, and none supplies a check the implementer did not write.

**Gaps**
- **I** There is no witness slot. `ticket-template.md` has Given/When/Then and "Must not change" Boundaries (`:35-39,54`), but no must-reject case and no "fails on old code" witness, which paper A4 (`01-model.md:68`) and TRACKER C4 (`V/docs/factory-v2/TRACKER.md:22`) require.
- **F** The factory intake fills the A4 gap only: it writes `accept-*` and `reject-*` examples itself from Sofia's criteria and freezes them (`V/plugins/factory/skills/intake/SKILL.md:14-18`; `references/bmad.md:46-47`).
- **F** Intake then hands straight to `factory:loop` in the same session (`intake/SKILL.md:88-89`).
- **I** So the examples and the code come from one context, and A6 stays open, which matches the HARD-51 finding that frozen examples were written by the implementing agent (`CONTEXT.md:41`).

**Cost**
- **unverified** BMad's per-PR cost and turn count are unmeasured, and no BMad arm exists in any benchmark run here (`V/docs/factory-v2/TRACKER.md:129`, B5 is "idea").
- **I** The run has these stages: render workflow, find, plan file, RFD gate, implement (maybe a subagent), verification, review lens(es), triage log and Auto Run Result. This is heavy for a 20-line fix.
- **I** Do not assume build-auto is cheaper than the HARD-51 factory arm (43% ceremony).

## 3. How artifacts stay in sync when a change lands

### 3.1 Mechanisms (all F)

**1. One writer per document** (`working-in-an-organization.md:24-33`)
- "Tell the user never to hand-edit `prd-<slug>.md`" (`:18`).

**2. Change propagation is ordered and explicit** (`working-in-an-organization.md:59-68`)
1. John updates the PRD and surfaces conflicts.
2. Sofia updates the initiative Requirements. "Requirement ids stay stable, and she names the epics and stories that no longer match".
3. Architecture is updated if a shared decision changed.
4. Sofia re-slices. "Existing plans retain status".
- **Who wins:** when the PRD and a ticket disagree, "the ticket's Requirements win and the PRD is a source" (`:20`).

**3. Memlog as the authority** (`spec.md:15-35`)
- The memlog is append-only, one line per entry, written through `memlog.py append --type decision|constraint|requirement|assumption|question|direction|note|event`. A later entry supersedes an earlier one.
- On update, every `sources:` file is re-read and ids are preserved (`:27`).
- A changed source is read against the memlog. Each disagreement goes to the user as fix or ignore (`:35`).
- "Requirement ids are never reused or renumbered" (`:57`).

**4. Replan** (`references/replan.md:3-11`)
- "Leave the remaining tickets true and nothing already built rewritten. No proposal file."
- A dated `Decision:` line goes in each container touched.
- A midstream change in a build means "talk to Sofia … to replan" (`help/implementation-skills.md:18`).

**5. Builds never edit intent**
- `<intent-contract>` is immutable. A defect rooted in it becomes `intent gap` and blocks (`step-04:105-107`).
- The build never writes the ticket (`step-01:35`).

**6. Code → docs reconciliation is proposed, not applied**
- The retro's "Spec-to-implementation reconciliation" view (`references/aggregate-views.md:13`).
- "an uncertain interpretation is never written into a ticket automatically" (`acceptance-verdict.md:19`).
- Previous-retro follow-through separates "no evidence found" from "not done" (`:32`).

**7. Agent rules**
- `bmad-project-context` refresh diffs from the recorded SHA with `git log --diff-filter=DR` (`SKILL.md:91`).
- "A check that lands deletes its line" (`references/best-practices.md:63`).
- "ask first whether a hook, lint rule, or CI check enforces it better than prose" (`SKILL.md:70`).

**8. Plans are live state**
- Deleting plans turns completed entries back into planned ones. The output folder may be its own git repo (`help/artifact-lifetime.md:3-9`).

**9. Trackers**
- "Nothing syncs on its own: files and tracker line up only when the user asks Sofia. She never pushes" (`ticketing-setup.md:25`; also `working-in-an-organization.md:72`).
- `mirror` never writes `status`, "which is the build's" (`B/method/scripts/tickets.py:1380`).

### 3.2 Inferences: where BMad sync breaks for a 24/7 factory

**I. Every sync step is human-invoked.**
- Nothing watches `sources:` for changes. Sofia re-reads them only when called.
- `tickets.py status` detects only `after`/`hitl` drift (`tickets.py:530-536`). It does not detect text drift between an R line and the code or tests.

**I. Conflicts need a person.**
- "never settled silently" plus the user deciding fix or ignore is right at criteria time.
- It is wrong mid-build, which violates "no mid-build stops".
- Sofia's headless mode is the bridge: "do not stop to ask; gaps become `Open question:` lines and choices `Assumption:` lines, the checks still run" (`S/bmad-agent-po/workflow.md:58`).

**I. Changes made outside BMad are invisible to the tree.**
- Commits not made by a build leave no plan.
- **Real instance:** the factory's own spine cites an untracked initiative file (§0). Its memlog R1 text already differs from the initiative's R1 (`.memlog.md` line 7 vs `initiative-factory-v2-core.md:29`). This difference may be a legitimate later supersede; unverified.

## 4. Keep vs drop for near-zero ceremony per PR

**Keep: port the mechanism into kernel, CI or the merge queue, not prose (I)**

| Keep | Source (F) | Factory form (I) |
|---|---|---|
| The ticket is the spec; criteria outlive the chat ("a requirement that lives only in a conversation does not exist") | `help.md:9`; `S/bmad-agent-po/customize.toml:28` | Ledger entries plus frozen examples are the only intent the loop reads. |
| Stable ids, never reused; `covers` traceability | `spec.md:57`; `tickets-template.toml` | Ledger ids (`I<n>`, SPINE AD-6) carry `bmad_ref`. A CI check fails on dangling refs. |
| An append-only typed log with supersede | `spec.md:15-35` | Already in `intent/log.jsonl` (`V/docs/factory-v2/SPINE.md:147-150`). |
| "Done is one runnable check"; "Split, never shrink" | `slice.md:80-81` | Every ticket admits only with a runnable accept case and a reject case (intake already does this). |
| Plan frontmatter as machine status; "chat is not proof" | `unattended-builds.md:54` | `runs/<id>.json`, written only by the kernel. |
| Immutable intent block; `intent_gap` vs `bad_plan` vs `patch` triage; save a patch on intent gap | `step-04:92-107` | Maps to the factory's park/escalate vs retry. The saved patch is evidence for the escalation. |
| Matrix Test Audit ("never edit the expectation to match the code"); verification-gap rules (a named regression is required; snapshot, no-throw and mock checks do not count) | `step-03:57-59`; `review-prompts/verification-gap.md:5,45,55` | The gate checks that each criterion row maps to an executed test. Use the lens as an admission rule for fitness functions. |
| Never weaken an assertion; keep a found bug as an expected failure; no retries for flakes | `bmad-qa-generate-e2e-tests/workflow.md:64-66` | Kernel guard on frozen examples (already planned, SPINE AD-5 and the hooks at `:256`). |
| Synchronous subagents only | `build-auto/workflow.md:39` | Stop-hook and turn-control rule (paper A5). |
| A typed list of blocked reasons; retry by status reset | `unattended-builds.md:35-46` | Escalation trigger codes (paper X1-X8). |
| Retro: deterministic aggregate views (architecture delta, duplication, spec-to-implementation); "no evidence found" vs "not done"; machine verdict in frontmatter | `aggregate-views.md:5-13`; `acceptance-verdict.md:32,36-56` | A weekly drift job over the merged range. Its verdict gates the next epic or queue. |
| Project context: prefer a check over prose; provenance SHA; four deletion grounds | `bmad-project-context/SKILL.md:70,91`; `best-practices.md:75-82` | "Encode lessons in structure" (pstack /correct, `CONTEXT.md:56`). |
| Tracer bullet first; refactor sweep at epic end | `S/bmad-agent-po/customize.toml:136-142` | A queue-ordering rule for the showcase's 20 PRs. |

**Drop for the per-PR path (I)**
- Personas, menus, greetings and icons. Amelia is told to "fully embody this persona" (`S/bmad-agent-dev/SKILL.md` Step 3).
- Party mode (`retro workflow.md:89-91`, already "never runs headless").
- The coaching paths, which are the default in architecture (`SKILL.md:21`).
- Forge and elicitation HTML reports (`forge SKILL.md:110`).
- Per-step user approvals. In `bmad-project-context` "the user approves every write" (`:10`). The qa-e2e scenario halt is at `workflow.md:36`.
- Attended checkpoints (`bmad-build/workflow.md:71,80`).
- A thorough four-lens review on every PR. Gate it on `risk` instead (`plan-template.md:10`).
- Re-rendering workflow templates via `uv` per invocation.
- The plan-token sizing ritual.
- The full PRD → architecture → epic refine chain for small work. BMad itself says a single builder needs no PRD (`working-in-an-organization.md:7-11`).

**Keep only at criteria time (I)**
- Forge-idea's "one question at a time, find discoverable answers yourself" (`forge SKILL.md:70-76`). It matches asking many questions before work starts (CONTEXT.md G10).
- Advanced elicitation's cold-reader brief (`SKILL.md:29-37`). It can harden criteria before freeze.
- Neither belongs in the loop.

**BMad lacks; the factory must add (I)**
- A must-reject or witness case per criterion (A4).
- Oracles independent of the implementer (A6).
- A server-side exclusive gate and merge (A1). BMad stops at a local commit.
- An automatic deferred → ticket path.
- Source-change detection.
- A dispatcher. `bmad-loop` is not dispatching (`unattended-builds.md:9`), and its source was not found upstream (§6).

## 5. Keeping BMad planning docs in sync with the factory criteria ledger

### 5.1 What the factory has already decided (F)

- **Ledger as truth:** "External planning docs: BMad's PRD, architecture and stories are treated as views of the ledger, checked by traceability ids" (`V/docs/research/factory-v2/paper/05-judgment-and-shipping.md:127`). The ledger is append-only, and removal needs a supersede with authority (`paper/01-model.md` A3, A8).
- **Intake:** `factory:start` → `factory:intake`. "Sofia writes the ticket into `.factory/tickets/`, then `factory freeze` locks it" (`SPINE.md:293`, AD-14). BMad intake is the one non-CLI writer under `.factory/` (`SPINE.md:40`).
- **Layout:** `.factory/tickets/<id>/` holds `ticket.md, examples/, examples.lock`. The BMad story ref goes in `source:` (`SPINE.md:123,136`).
- **Intent record:** entries have the shape `{id: I<n>, type: spec|principle|decision|preference|note|lesson, source: prompt|intake|developer|event, supersedes, status: active|pending}` (`SPINE.md:147`).
- **The intake bridge** (`V/plugins/factory/skills/intake/references/bmad.md`):
  - Sofia is invoked with the intent entries as sources (`:19-21`).
  - An unanswerable question means park (`:23-24`).
  - Sofia's story file stays "the BMad source of truth for her board", and the factory ticket is "what the loop builds" (`:41-42`).
  - Examples are written by intake, not Sofia (`:46-47`).
  - Intake parks rather than waits when `unattended: true` (`intake/SKILL.md:66-67`).

### 5.2 Tensions to resolve

**T1. Layout and two status machines.**
- **F** BMad stories are `tickets.toml` entries. Status lives in a `*-plan.md` beside them (`tickets-template.toml:4`).
- **F** The factory has one folder per ticket. Status lives in `runs/<id>.json`.
- **I** Pick one status authority: the factory run record. Mirror it to BMad by calling `tickets.py mark <ref> built|done|blocked --blocked <reason>`, BMad's sanctioned orchestrator path (`board.md:50-54`). Never write plan files directly.

**T2. Direction of truth.**
- **F** BMad says the ticket wins over the PRD (`working-in-an-organization.md:20`).
- **F** The paper says docs are views of the ledger.
- **I** Recommendation: the ledger plus frozen examples are the single authority for *what is verified and shipped*.
- **I** BMad files are the single authority for *planning prose and ids*.
- **I** Each direction has exactly one writer:
  - BMad → ledger at criteria time (import: R/AD lines become ledger entries);
  - ledger → BMad only through BMad's own writers. `tickets.py mark` is the documented orchestrator write (`working-in-an-organization.md:73`; `unattended-builds.md:22`). Writing Decision/Event lines with `memlog.py append` from the factory is my proposal; BMad documents that writer for its own skills, not for an orchestrator (`spec.md:15-22`);
  - never hand edits.

**T3. Human-mediated sync vs no mid-build stops.**
- **I** Run Sofia headless at intake. `Open question:` lines become ledger `pending` entries and trigger escalation before freeze.
- **I** `Assumption:` lines become `decision` entries with `source: intake`, which the developer can supersede later.
- **I** After freeze, a BMad-side change never edits a frozen ticket. It produces a supersede plus a new intake, which is SPINE's own rule (`intake/SKILL.md:82-84`).

**T4. BMad version drift.**
- **F** The factory pins 6.13.0-next. Upstream 7.2.0 calls `R<n>` and Given/When/Then "legacy". It adds `REQ-NN`/`E0X-REQ-xx` EARS lines, `INV-N`, `OKR-N` and `CAP-N` (`UP/docs/reference/ticket-tree.md:44,65-67`).
- **I** The ledger must store BMad ids as opaque strings (`bmad_ref = <path>#<id>`) plus a hash of the line text. Do not parse their shape.
- **I** Pin the BMad version in `installed.json`, and add a contract test that fails on an upgrade that changes `tickets.py` output keys.

**T5. Versioning.**
- **F** The factory's own BMad tree is untracked (§0).
- **I** `output_folder` must be committed in the target repo, or sit in its own repo (`artifact-lifetime.md:9`). Otherwise "views of the ledger" cannot be checked in CI.

### 5.3 Proposed mapping (I unless cited)

| BMad artifact | Ledger or kernel side | Check that keeps them in sync |
|---|---|---|
| Initiative or epic `R<n> (<src ids>): …` line | `spec` entry, `source: intake`, `bmad_ref` plus text hash | Every active BMad id has exactly one active ledger entry. A hash mismatch is stale and needs re-intake or a supersede. |
| Constraints and architecture `AD-n` Rule (one-test rule, `bmad-architecture/SKILL.md:9-13`) | `principle` or `decision` entry; the rule compiles to a fitness-function check where possible | Each AD either has a check id or is listed as prose-only. |
| Entry `verify` or story Given/When/Then | `examples/accept-*` plus `reject-*` (or `NO_REJECT.md`), frozen (intake `SKILL.md:14-18`) | Each example names the R ids it proves. Each R id covered by the ticket has at least one example. |
| `.memlog.md` decision, assumption or question | `decision`, or `pending` with an escalation | Pending entries block freeze. |
| Replan `Decision:` / `Dropped:` line (`replan.md:11`; `board.md:60`) | `supersedes` event with authority (A8) | A Dropped id with an active ledger entry fails the check. |
| Plan `status` / `blocked_reason` | Run phase / park question | The orchestrator writes BMad only via `tickets.py mark`. `done` is set after the server gate merges. |
| `deferred:` YAML in the plan (`plan-template.md:18`) | New backlog ticket, or a ledger `note` | No deferred item is left unrouted after N days. |
| Retro `verdict` plus ADRs (`retro-document.md:15`) | Epic gate input; an ADR becomes a `decision` entry | The next epic's tickets do not enter the ready queue while the verdict is `rejected`. |

**Mechanics (I)**
- A deterministic `factory` subcommand (say `bmad-check`) runs in CI and at intake. It reads `tickets.py status/find` JSON plus `intent/log.jsonl` and reports dangling, stale, uncovered and orphan items.
- It never edits BMad files. When a check fails, the change is routed to a headless Sofia update before the next freeze.
- On 7.2.0, upstream `tickets.py trace` already returns `uncovered_ids, dangling_covers, covers_drift, plan_coverage, clean` (`UP/skills/method/bmod-method/scripts/tickets.py` HELP "trace"). Reuse it rather than re-implement, if the factory upgrades.

## 6. Upstream delta, 6.13.0-next (installed) → 7.2.0 (UP, c978bf8)

The items under "New in 7.2.0" are absent from the installed files unless marked.
- **F** `grep` of the installed `bmad-build-auto`, `bmad-agent-po` and `bmod-method` found no `tickets.py trace`, `tickets.py note`, `EARS` or `INV-`.
- **F** The installed parser has no `trace/note/add/body`.
- **F** `NO_VCS` *is* installed (`step-03-implement.md:19`).

**New in 7.2.0**
- **F** `tickets.py` adds `trace` (requirement, OKR, invariant and context coverage, plus plan alignment), `note` (a one-line handoff to an unstarted later ticket), `add` and `body` (`UP/skills/method/bmod-method/scripts/tickets.py`, 3941 lines; HELP keys "trace", "note", "body", "add").
- **F** It ships a machine spec for orchestrators: `UP/docs/reference/autonomous-loop-contract.md`. The spec covers:
  - 17 blocking conditions. **Already installed**: all 17 strings are in the installed step files (§2.2). What is new is one consolidated contract document;
  - a resume table. **Already installed** in prose (`unattended-builds.md:25-31`);
  - a deferred-findings YAML schema. **Already installed** as the item shape in `step-04-review.md:133-144` and `plan-template.md:18`;
  - "Identify a ticket's commit range with `<baseline_revision>..<next ticket's baseline_revision>`";
  - "Treat `blocked` as a routing signal".
- **F** Amelia (`bmad-agent-dev`) "launches one `bmad-build-auto` worker per story in order" and skips `hitl` stories (`UP/docs/build/autonomous-development-loops.md`, Option 1).
  - The installed Amelia `SKILL.md` has no such batch driver (grep for unattended, build-auto and orchestrat: no match).
- **F** Refined Story files use "flat atomic EARS requirements"; Given/When/Then is "legacy" (`UP/docs/reference/ticket-tree.md:44,75`).
- **F** `bmad-loop`: no such path in the upstream tree at `c978bf8` (searched via `gh api` tree listing), and it is not installed. Its source is unreachable.
- **F** `status` adds `unadopted_runs`, `open_questions_count` and `ready_entries` (`:212-222`).

**Implications (I)**
- 7.2.0 closes part of the §3.2 gap: `trace` detects covers drift, and `open_questions_count` is a criteria-readiness signal.
- It still has no source-change watcher, no push and no merge.
- An upgrade changes the id shapes the factory would key on (T4).

## 7. Sources read

**Installed (`S/` and `B/`)**
- `bmad`: SKILL, `references/help.md`, `initiative.md`.
- `bmod-method/help/`: help, planning-skills, ticketing-and-epics, ticketing-setup, unattended-builds, artifact-lifetime, implementation-skills, validation-skills, review-choices, working-in-an-organization.
- `bmad-agent-po`: workflow; references spec, replan, slice, board, ticket, validate, validate-checks, store-setup; assets ticket-template, tickets-template.toml; `config/repo-ticketing.toml`; customize.
- `bmad-build-auto`: SKILL, workflow, steps 01-04, plan-template, customize, claims-check, verification-gap.
- `bmad-build`: workflow, step-05.
- `bmad-code-review`: steps 01, 04, 05.
- `bmad-review`.
- `bmad-architecture`: SKILL, headless, spine-template.
- `bmad-project-context`: SKILL, template, best-practices.
- `bmad-retrospective`: workflow, acceptance-verdict, retro-document, aggregate-views, evidence-gathering.
- `bmad-forge-idea`, `bmad-advanced-elicitation`.
- `bmad-qa-generate-e2e-tests`: SKILL, workflow.
- `bmad-agent-dev`: SKILL.
- `B/method/scripts/tickets.py` (parser, mirror).

**Factory (`V/`)**
- `SPINE.md` §AD-5, AD-6, AD-14, stack table.
- `paper/01-model.md` §4, `paper/05-judgment-and-shipping.md:115-127`.
- `sources/09-intent-drift-bmad.md` (parts).
- `plugins/factory/skills/intake/SKILL.md`, `references/bmad.md`.

**Upstream (`UP/`)**
- `docs/reference/autonomous-loop-contract.md`.
- `docs/build/autonomous-development-loops.md`.
- `docs/reference/ticket-tree.md`.
- `skills/method/bmod-method/bmod.toml` and `scripts/tickets.py`.
