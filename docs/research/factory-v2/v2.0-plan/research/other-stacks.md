# Other agent stacks: criteria, verification, autonomy, long-running work

Survey for the Software Factory v2.0 plan. Written 2026-12-04. Scratch research note, not committed.
Builds on `CONTEXT.md` (v2.0 goals, HARD-51, pstack, the evidence machine, the partition theorem). It does not re-derive any of that.

## How to read this note

- **Citation tiers.**
  - **[P] primary:** a repo file at a pinned SHA (`owner/repo@sha:path:line`) or a vendor page fetched on 2026-12-04 (URL).
  - **[S] search summary:** a web-search synthesis whose primary page I did not fetch. Treat it as a lead, not a fact.
  - **unverified:** a claim I could not source.
- **Pinned SHAs (HEAD on 2026-12-04):**

  | Repo | SHA |
  |---|---|
  | obra/superpowers | 22f0b46 |
  | github/spec-kit | 28dd472 |
  | ghuntley/how-to-ralph-wiggum | 88d488a |
  | snarktank/ralph | 6c53cb0 |
  | buildermethods/agent-os | e892e61 |
  | anthropics/claude-plugins-official | c806413 |

  spec-kit HEAD moved during the session, so I re-fetched it at 28dd472. Every repo line cited below was re-checked against these SHAs; section 8 lists the files.
- **Facts and inferences are kept apart.** An inference starts with "Inference:"; every other bullet in a stack section is a sourced fact.
- **Cost lens.** HARD-51 showed 43% of factory tool calls were ceremony, at 3.6x cost, for no gain (CONTEXT.md:41). So every adopt item says three things:
  - when it runs: at criteria time (the human is present, once per ticket), at build time (agent tokens on every PR), or with zero agents (kernel, hook, CI or merge queue);
  - where it is enforced;
  - roughly what it costs per PR.

## Bottom line

1. **No stack combines the factory's three bets in code: persistent intent, enforcement in code, and drift control across weeks.** Each piece exists somewhere:
   - criteria quality checks at intake: spec-kit, Kiro;
   - an exact-head merge gate that starts no agent: OpenHands' software-factory recipe;
   - an "also fails on base" differential: Amp Ship;
   - a file ledger that the agent trusts over its own memory: Superpowers SDD.

   None of them chains these into one mechanised loop from criteria to evidence to merge. Inference: that combination is the factory's defensible space, and it overlaps pstack only partly (CONTEXT.md:50-57).
2. **Every durable long-running loop is a chain of short sessions with its state in files.**
   - Ralph runs a fresh process per iteration (ghuntley/how-to-ralph-wiggum README.md:73, :229-233).
   - SDD keeps a ledger that survives compaction (obra/superpowers skills/subagent-driven-development/SKILL.md:108-126).
   - OpenHands polls on a 5-minute cron.
   - Copilot caps a session at 59 minutes.
   - Devin's rule of thumb is "three hours or less".

   No stack runs one session for weeks. 24/7 work comes from event wakes plus bounded sessions plus on-disk state.
3. **Criteria formats are converging**: user stories with Given/When/Then or EARS, numbered measurable success criteria, and explicit [NEEDS CLARIFICATION] markers. **No stack turns implicit requirements into self-run checks.**
   - Checklists are LLM-interpreted, "no 100% guarantee" (martinfowler.com SDD article).
   - Kiro's property-based tests are the closest, but they are IDE-only and optional (kiro.dev/docs/specs/correctness/).

   That gap is the factory's implicit-requirement catalogue (Vineer's 12 words).
4. **Verification independence forms a ladder, and most hosted agents sit on rung 2** (the agent runs its own tests). Only OpenHands' factory recipe documents rung 5: a deterministic merge, with no agent, of the exact head carrying independent statuses, re-checked after any change. pstack's autopilot-full has the same exact-head and re-check shape, but its verdict comes from a swarm of agents (pstack-dump.md:88).
5. **A ceremony backlash is documented outside our repo.**
   - Agent OS v3 retired its orchestration phases and v2.1 removed verifiers as "bloat".
   - Superpowers records its own costliest failures: re-dispatch after compaction, and a 42k-char dispatch.
   - martinfowler.com reports Kiro turning a small bug into 16 acceptance criteria.

   This corroborates HARD-51: process must scale with risk.
6. **Evidence vacuum.** I found no independent, controlled A/B of any workflow layer against a plain agent on multi-PR work.
   - Every number found is vendor-reported, with a vendor-defined metric: Devin 67% merged, Bugbot 78% "resolution" (judged by an LLM), Aider writing 88% of its own release, Factory's self-run Terminal-Bench.
   - Inference: a pre-registered 20-PR showcase against plain Claude Code and pstack would be the first public evidence of its kind.

## Verification independence ladder (used in the table)

| Rung | Who decides "done" | Examples |
|---|---|---|
| 1 | The agent says so (self-attested flag or string) | snarktank/ralph `passes: true` (prompt.md:15) and `<promise>COMPLETE</promise>` grep (ralph.sh:99); claude-plugins-official ralph-loop exact-string promise (plugins/ralph-loop/README.md:134) |
| 2 | The agent runs tests itself and judges the result | Aider `--auto-test`; Codex "iteratively run tests until it receives a passing result"; Copilot; Cursor cloud agents |
| 3 | A separate reviewer or verifier agent, same session owner | Superpowers task review; Kiro autonomous "verification agent"; Factory Missions validation workers; OpenHands critic |
| 4 | A separate judge audits the transcript for evidence, failing closed | OpenHands conversation-goal judge (unparseable verdict means `complete=False`) |
| 5 | A deterministic gate merges only the exact head with independent statuses, and re-accepts after any change | OpenHands software-factory watchdog ("starts no agent"). Near miss: pstack autopilot-full checks the exact head and re-checks after changes, but with a swarm of agents (CONTEXT.md:54; pstack-dump.md:88) |

## 1. Per-stack findings

### 1.1 obra/superpowers (Claude Code plugin, about 333k stars)

**Core loop**
- Brainstorm, then show the spec in chunks, then write a plan "clear enough for an enthusiastic junior engineer with poor taste, no judgement ... and an aversion to testing", then run subagent-driven development (SDD) (README.md:38-46).
- SDD runs one fresh implementer per task, then a task review covering spec and quality, then a final review of the whole branch (skills/subagent-driven-development/SKILL.md:8,12). It runs without stopping (:17).
- The 7-step workflow (README.md:308-324):
  - start in a worktree with a clean test baseline;
  - break the plan into tasks of 2-5 minutes, each with exact paths and verification steps (:314);
  - follow TDD: "Deletes code written before tests" (:318).
- Quote: "Mandatory workflows, not suggestions" (README.md:324).

**Criteria: capture and storage**
- The design doc goes to `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md` and is committed (skills/brainstorming/SKILL.md:246).
- "Nothing gets built until your human partner approves the design doc" (:270).
- Plans go to `docs/superpowers/plans/...` (skills/writing-plans/SKILL.md:16). Each plan has a Global Constraints section (:70).
- Every task carries "A verification step: the command to run and the output that means it" (:152).
- The spec is the authority; a ruling made without one is provisional (SDD SKILL.md:130-134).
- A task-brief file is the single source of exact values (:203-215).

**Verification**
- Gate: "NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE" (skills/verification-before-completion/SKILL.md:17).
- Its table says "Agent completed" is not proved by "VCS diff shows changes" or "Agent reports success" (:47), and "Requirements met" needs a "Line-by-line checklist", not just "Tests passing" (:48).
- Red-green check: revert the fix and the test must fail (:84).
- The task review is never skipped, and self-review never replaces it (SDD :255-259).
- Implementers never spawn their own reviewers (:225-230).
- The review diff is built from the recorded BASE, never HEAD~1 (:261-270).
- Reviewers must not pre-judge findings (:285-290).
- Fix loop (references/fix-loop.md):
  - at most 5 rounds (:20-21);
  - rounds 1-3 resume the original implementer; rounds 4-5 use a fresh implementer on a more capable model (:23-34);
  - each round reports covering tests, the command and its output (:36-42);
  - after round 5 a breaker parks findings, each with a ruling (:59-75).

**Unattended running and duration**
- "Rulings, not stalls": a running plan does not wait on a human (SDD :19-25). Each decision is logged as `Ruling: <what> — <why> — <what it costs if wrong>` (:23).
- Only four things stop a run (:27-31):
  - an irreversible or destructive operation;
  - a security-sensitive action;
  - a side effect outside the worktree (merge, push, publish);
  - a plan so broken that every path is a guess.
- Duration: "not uncommon for your agent to work autonomously for a couple hours at a time" (README.md:44).
- Implementers never run in parallel (SDD :235).

**Persistence**
- Per-plan ledger at `.superpowers/sdd/<plan>/progress.md`. Its first line is an identity line, `# SDD ledger — plan: <path>` (:113-126). Instruction: "trust the ledger and `git log` over your own recollection" (:126).
- Completion lines: `Task <N>: complete (commits <base7>..<head7>, review clean)` or `... <K> parked` (:313-314).
- Motivation (:108-111): after compaction, controllers lost state and re-dispatched completed tasks, "the single most expensive failure observed".
- A second cost lesson (:220-224): one dispatch hit 42k chars, 99% of it pasted history.

**Evidence**
- The project records behaviour evals in a separate superpowers-evals repo (Quorum harness, Gauntlet QA agent) (docs/testing.md:3-6, :27). Not read.
- Internal RED-to-GREEN pressure test: 5 sonnet subagents per arm, hand-scored, 25 RED repetitions (docs/superpowers/specs/2026-07-06-sdd-plan-scoped-workspace-eval-results.md:3-7, :38-45).
- I found no end-to-end benchmark against a plain agent (unverified absence).

**Strongest idea:** "rulings, not stalls" plus the four-item stop list, recorded in a ledger whose identity line lets the agent trust files over memory.

**Inference**
- The stop list is the closest public match to the factory's rule: no human mid-build, escalate only on gaps, contradictions or irreversible actions (CONTEXT.md:64).
- The per-task review plus a 5-round fix loop is build-time ceremony on every task, the cost pattern HARD-51 punished.

### 1.2 github/spec-kit (about 154k stars)

**Core loop**
- Steps: constitution, then specify, plan, tasks, implement and converge (README.md:105-121).
- "Repeat implement and converge until convergence reports `Converged`" (:121).
- Commands run "one at a time, reviewing each result before continuing" (:107).

**Criteria: capture and storage**
- templates/spec-template.md defines:
  - prioritized user stories, each independently testable, with Given/When/Then scenarios (:11-37, scenario lines :36-37);
  - `FR-###` requirements, with `[NEEDS CLARIFICATION: ...]` markers in place of guesses (:90-99);
  - a mandatory Success Criteria section of measurable, technology-agnostic `SC-###` items (:106-118);
  - Assumptions (:120).
- `/checklist` produces "Unit Tests for English": they test requirement quality, "NOT for verification/testing" (templates/commands/checklist.md:9-28). The tool "MUST NOT mark generated items `[x]`" (:33-35).
- The constitution lives at `/memory/constitution.md` (templates/commands/analyze.md:60).

**Verification**
- `/analyze` is "STRICTLY READ-ONLY" (analyze.md:58).
- "Constitution conflicts are automatically CRITICAL" (:60). An "untestable acceptance criterion" is HIGH (:171).
- `/converge` (templates/commands/converge.md):
  - judges the present code against spec, plan and tasks and appends unmet work as new tasks (:2, :59-66);
  - "not a diff tool ... no git, no branch comparison, no history" (:68-69);
  - is "APPEND-ONLY, NEVER REWRITE" (:73), and leaves tasks.md "byte-for-byte unchanged" when converged (:83);
  - treats the constitution as "non-negotiable" (:86).
- martinfowler.com notes that checklists are "interpreted by AI, so there is no 100% guarantee", and that the same spec gave non-deterministic output (https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html).

**Unattended running and duration:** not designed for it. The documented flow is one command at a time with human review (README.md:107). No duration is stated.

**Persistence**
- Feature directories hold spec.md, plan.md and tasks.md. Four persistence models are documented, and "None is the default" (docs/how-to/persisting-specs.md:8).
  - Flow-back: its "main risk is silent divergence" (:60).
  - Flow-forward: "each feature directory should remain a historical record" (:66).
  - Living spec: spec.md is the contract (:84-86).
- All four keep the constitution (:10-14).
- "The implementation is evidence for the discussion, not a replacement source of requirements" (docs/how-to/evolving-specs.md:16).
- The core has no command that reconciles automatically (:40).

**Evidence**
- No quantitative results published (none found).
- martinfowler.com saw duplicate code generated from spec-kit (independent anecdote).

**Strongest idea:** check the quality of the criteria at criteria time:
- SC-### measurable criteria;
- [NEEDS CLARIFICATION] markers instead of guesses;
- "unit tests for English";
- a read-only analyze that rates an untestable criterion HIGH and a constitution conflict CRITICAL.

**Inference**
- All of this runs while the human is present, which matches asking many questions before work starts (CONTEXT.md G10) at no build-time cost.
- Converge is the only public drift checker found, but an LLM reads it with "no git". The factory version should be a kernel query: every criterion without fresh evidence at HEAD becomes a ticket.

### 1.3 Kiro (AWS): specs, steering, hooks, autonomous agent

**Core loop**
- Spec phases: Requirements (or Bug Analysis), then Design, then Tasks (https://kiro.dev/docs/specs/).
- Tasks run in waves: "Waves execute sequentially; tasks within a wave execute concurrently" (same page).
- Quick Spec runs all three phases without approval gates, after clarifying questions up front (https://kiro.dev/docs/specs/feature-specs/).

**Criteria: capture and storage**
- requirements.md holds user stories and acceptance criteria in EARS form: "WHEN [condition/event] THE SYSTEM SHALL [expected behavior]". Each requirement "can be directly translated into test cases" (feature-specs page).
- bugfix.md records current, expected and unchanged behaviour (https://kiro.dev/docs/specs/).
- "Analyze Requirements" checks for inconsistencies, ambiguities and gaps (same page).
- Steering:
  - `.kiro/steering/` holds product.md, tech.md and structure.md; global steering lives in `~/.kiro/steering`;
  - inclusion modes are always, fileMatch, manual and auto; AGENTS.md is supported;
  - "Treat steering changes like code changes - require reviews" (https://kiro.dev/docs/steering/).
- The exact on-disk path of spec files (`.kiro/specs/...`) is unverified.

**Verification**
- Correctness properties: Kiro "extracts properties from your EARS-formatted requirements" in the design phase and generates property-based tests (https://kiro.dev/docs/specs/correctness/, fetched).
  - Each property links to its requirement and task.
  - On a failure, the user decides whether to change the code, the test or the requirement.
  - Property tests are optional by default and IDE-only.
  - Stated limits: "not formal verification", and weak properties can pass.
- Hooks live in `.kiro/hooks/<id>.json` (https://kiro.dev/docs/hooks/).
  - Example: a PostFileSave hook runs eslint.
  - PreToolUse can block a tool call.
  - The default command timeout is 60 s.
- Autonomous agent: "a verification agent checks output before moving forward". It runs full test suites and opens tested PRs (https://kiro.dev/blog/introducing-kiro-autonomous-agent/).

**Unattended running and duration**
- Each task gets an isolated sandbox. Up to 10 tasks run concurrently, with weekly limits in preview. The agent "isn't session-based" (blog above).
- Announced 2025-12-02 as a frontier agent that works "hours or days" (https://aws.amazon.com/ai/frontier-agents; https://www.techcrunch.com/2025/12/02/amazon-previews-3-ai-agents-including-kiro-that-can-code-on-its-own-for-days/).
- The autonomous agent "defines requirements and acceptance criteria"; where it stores them is not stated.

**Persistence**
- Steering, spec and hook files live in the repo.
- On Kiro Web, PR comments from the task's creator become learnings applied "to future work across all your repositories" (steering page). That store is held by the vendor.

**Evidence**
- No quantitative results found.
- martinfowler.com: Kiro turned a small bug into "4 user stories with 16 acceptance criteria" (independent anecdote).

**Strongest idea:** EARS acceptance criteria that map one-to-one to tests, plus the bugfix spec's explicit **unchanged behaviour** section.

**Inference**
- "Unchanged behaviour" is the partition theorem's out-of-scope half (CONTEXT.md:63) written as a criteria field. The factory should ask for it at intake and enforce it as an old==new differential.
- Property derivation from requirements is the nearest public analogue of compiling implicit requirements into checks.

### 1.4 The Ralph loop (Huntley) and its descendants

**Core loop**

Citations in this section use these short names: **HRW** = ghuntley/how-to-ralph-wiggum@88d488a, **SNK** = snarktank/ralph@6c53cb0, **RLP** = anthropics/claude-plugins-official@c806413 plugins/ralph-loop.

- `while :; do cat PROMPT.md | claude-code ; done`, doing one thing per loop (https://ghuntley.com/ralph/; the full article is newsletter-gated, see HRW README.md:37).
- The playbook form has three phases, two prompts and one loop (HRW README.md:41-93).
- Each iteration loads only PROMPT.md and AGENTS.md (HRW README.md:73).
- After each iteration the bash loop restarts with a fresh context window (HRW README.md:229-231).
- The reference script is HRW files/loop.sh:43-70. It pipes the prompt to `claude -p --dangerously-skip-permissions --output-format=stream-json --model opus`, then runs git push after every iteration, with an optional MAX_ITERATIONS.

**Criteria: capture and storage**
- `specs/` holds one spec per file, alongside `IMPLEMENTATION_PLAN.md` (shared state on disk, HRW README.md:233) and AGENTS.md, which stays operational only (HRW files/PROMPT_build.md:20).
- An AskUserQuestion interview runs during planning (HRW README.md:545-547).
- SNK's `prd.json` holds userStories with acceptanceCriteria, priority, passes and notes (SNK prd.json.example).

**Verification**
- "Backpressure" means any gate: tests, type checkers, security scanners.
- Acceptance-driven backpressure: test requirements are derived from acceptance criteria during planning, and the agent "can't claim done without required tests derived from acceptance criteria" (HRW README.md:538, :575).
- Non-deterministic backpressure uses an LLM-as-judge with a binary pass/fail for subjective criteria (HRW README.md:160, :539, :682-696).
- Build prompt rules (HRW files/PROMPT_build.md):
  - "Single sources of truth, no migrations/adapters. If tests unrelated to your work fail, resolve them" (:11);
  - git tag when green (:12);
  - "Implement functionality completely. Placeholders and stubs waste efforts" (:17);
  - up to 500 parallel Sonnet subagents for reading, but only one for build and tests (:1-5).
- SNK: the agent sets `passes: true` itself (SNK prompt.md:15). The loop ends when the output contains `<promise>COMPLETE</promise>` (SNK ralph.sh:99).
- RLP: a Stop hook blocks exit and feeds the same prompt back (RLP README.md:13-27). Completion is an exact string match (RLP README.md:134). `--max-iterations` defaults to unlimited (RLP README.md:60); the README says "Always use `--max-iterations`" (RLP README.md:121).

**Unattended running and duration**
- "A single task execution has no hard technical limit" (HRW README.md:239).
- "sit on the loop, not in it" (HRW README.md:185); "Tune it like a guitar" (:189); "the plan is disposable" (:198).
- SNK defaults to 10 iterations (SNK ralph.sh:9). It runs `amp --dangerously-allow-all` (SNK ralph.sh:92) or `claude --dangerously-skip-permissions --print` (SNK ralph.sh:95).
- Cost: about US$10 per hour (https://www.theregister.com/2026/01/27/ralph_wiggum_claude_loops/).
- Huntley: "you will wake up to a broken code base" (ghuntley.com/ralph).

**Persistence:** specs/, the plan file, AGENTS.md and git history. SNK adds an append-only `progress.txt` with a Codebase Patterns section at the top (SNK prompt.md:8, :20, :39), plus nearby AGENTS.md updates (SNK prompt.md:50-55).

**Evidence:** anecdotes only.
- A $50k contract delivered for $297, and the CURSED language, described as "not yet ready for launch" (ghuntley.com/ralph).
- The Register lists a ZX Spectrum tax app and clones.
- No controlled results found.

**Strongest idea:** a fresh context every iteration, state only in files, and **acceptance-driven backpressure**: the required tests are derived from the criteria before building, so "done" cannot be claimed without them.

**Inference**
- The loop is the right skeleton for 24/7 work, but rung-1 completion (a self-set flag or string) is exactly what lets slop through.
- The factory keeps the loop and replaces the completion signal with kernel-evaluated evidence.

### 1.5 OpenHands (about 95k stars)

**Core loop.** An agent SDK plus cloud automations. The "software factory" use case wires up four automations (https://docs.openhands.dev/openhands/usage/use-cases/software-factory.md):
- triage;
- developer;
- reviewer;
- watchdog.

They run on a `*/5` cron inside Docker workspaces.

**Criteria: capture and storage**
- Triage "establishes acceptance criteria before applying ready-for-dev" (software-factory page).
- Inference: the criteria live on the GitHub issue and the label carries the state. The page does not say where the criteria are stored.
- Repository skills replace the old microagents. A root AGENTS.md is always loaded (https://docs.openhands.dev/overview/skills/repo). New skills go in `.agents/skills/` [S].

**Verification**
- The reviewer "records exact-head review and test statuses".
- The watchdog "starts no agent". It merges only "a current branch with passing independent acceptance statuses and passing Actions runs".
- "Failed checks lead to revisions and fresh acceptance of the changed commit" (software-factory page).
- SDK conversation goal (https://docs.openhands.dev/sdk/guides/convo-goal.md):
  - a plain run "stops as soon as the agent thinks it is done";
  - a separate judge audits the transcript for "authoritative evidence";
  - an unparseable verdict means `complete=False`;
  - max_iterations defaults to 10.
- Critic: scores at FinishAction; max_iterations defaults to 3; cites arXiv:2603.03800 (https://docs.openhands.dev/sdk/guides/critic.md).

**Unattended running and duration**
- The cron runs indefinitely. Stale branches are re-reviewed (software-factory page).
- Event automations take webhooks with HMAC-SHA256 signatures and JMESPath filters (https://docs.openhands.dev/openhands/usage/automations/event-automations.md).
- The condenser claims "Up to 2x reduction in per-turn API costs" (https://docs.openhands.dev/sdk/guides/context-condenser.md).

**Persistence**
- Two memory files: `~/.openhands/memory/MEMORY.md` and `<workspace>/.openhands/memory/MEMORY.md`, plus daily notes read on demand (https://docs.openhands.dev/sdk/guides/persistent-memory.md).
- The memory cap is about 6,000 chars; past it the oldest lines are dropped. Teams may commit the memory files.
- Factory state lives in GitHub labels and statuses.

**Evidence**
- CodeAct 2.1 scored 53% on SWE-bench Verified in Nov 2024 (https://openhands.dev/blog/openhands-codeact-21-an-open-state-of-the-art-software-development-agent).
- OpenHands Index snapshots show model-level averages around 68-72 in 2026 [S, huggingface.co/datasets/OpenHands/openhands-index, not fetched].
- Factory recipe demo (software-factory page; vendor-reported, small):
  - repo neubig/airbnb-clone: 6 issues, 6 concurrent developers, PRs #87-#92 merged;
  - an earlier run on box-clone.

**Strongest idea:** a **zero-agent watchdog** that merges only the exact head carrying independent acceptance statuses and passing CI, and that requires fresh acceptance after any change.

**Inference**
- This is the only public design found that is shaped for the 10,000-PRs-a-month goal (CONTEXT.md G6, :65): the merge decision costs no tokens and cannot be argued with.
- The goal judge's fail-closed parse is a cheap rule worth copying.
- The memory cap that drops the oldest lines must never apply to criteria.

### 1.6 Agent OS (buildermethods, about 5.7k stars)

**Core loop**
- v3.0 (2026-01-20) moved spec writing into plan mode. "Implementation/orchestration phases retired—frontier models handle this well on their own now" (CHANGELOG.md:11, :23, :41).
- `/shape-spec` must run in plan mode (commands/agent-os/shape-spec.md:3, :13-23) and always uses AskUserQuestion (:7).

**Criteria: capture and storage**
- shape-spec gathers visuals, reference implementations, product context and standards (:42-106):
  - product context comes from `agent-os/product/` (mission.md, roadmap.md, tech-stack.md);
  - standards come from `agent-os/standards/index.yml`.
- Specs are written to `agent-os/specs/YYYY-MM-DD-HHMM-slug/` (:110-123).
- `/discover-standards` asks for the "why" behind each pattern found in the codebase (commands/agent-os/discover-standards.md:70-82). It writes them to `agent-os/standards/[folder]/` and indexes them in index.yml (:120, :139).

**Verification**
- v2.1.0 (2025-10-21) "Removed documentation & verification bloat" (CHANGELOG.md:59, :71, :125-133). That removed spec verification, per-task docs and specialized verifiers. A final verification remained.
- Inference: v3 lists no verifier of its own. None appears in the changelog entries or the two commands I read.

**Unattended running and duration:** not documented. It runs in-session, in the host agent's plan mode.

**Persistence:** the product, standards and specs folders in the repo.

**Evidence:** none published (none found).

**Strongest idea:** standards discovery that records the **why** behind each convention, plus the documented decision to **subtract** orchestration once models no longer needed it.

**Inference**
- The subtraction is independent experiential evidence that agrees with HARD-51: orchestration ceremony stopped paying.
- Dropping verification is the opposite lesson from the one the factory needs. Removing per-task prose verifiers is fine; removing the oracle is not.
- Standards with a why are raw material for the implicit-requirement catalogue.

### 1.7 Amp

**Core loop**
- Threads run in their own orb (a machine): "Send a prompt, close your laptop, and the agent keeps working" (https://ampcode.com/manual).
- Handoff starts a fresh thread. Markdown artifacts can be up to 2 MB. Commits carry an `Amp-Thread-ID` trailer (https://ampcode.com/docs/markdown/threads).

**Criteria: capture and storage**
- AGENTS.md is read from the cwd and its parents, and from subtrees as they are read. It falls back to AGENT.md or CLAUDE.md and includes `.claude/rules/` (https://ampcode.com/docs/customize/agents-md).
- Front matter globs scope a rule to paths.
- Workspace guidance is not passed to subagents.
- Suggested prompt: "Update AGENTS.md based on what I told you in this thread".
- No dedicated spec artifact was found.

**Verification**
- The Oracle subagent "reviews code and advises on hard decisions, and it never edits files" (https://ampcode.com/docs/markdown/models-and-subagents).
- Ship commits, rebases, tests and pushes (https://ampcode.com/docs/markdown/orbs/shipping).
  - It ignores a failing test only after confirming "the same test also fails on the base branch".
  - A custom Ship prompt can be up to 10,000 chars.

**Unattended running and duration**
- Automations wake an orb on a schedule or a webhook. The prompt should say when a monitor stops (https://ampcode.com/docs/markdown/orbs/automations).
- Handlers get 30 s, with retries and rate limits.
- "Amp does not verify signatures" on incoming webhooks.
- No maximum run time was found.

**Persistence:** AGENTS.md files in the repo. Threads are stored by Amp, and the commit trailer links each commit to its thread.

**Evidence:** none found.

**Strongest idea:** the **base-branch differential** for failures. A red test blocks shipping unless it is also red on base.

**Inference**
- This is the partition theorem's out-of-scope rule (old==new), applied at ship time at near-zero cost.
- The factory should make it a merge-queue check, not prompt text.
- Unsigned webhooks are a gap the factory must not copy, since 24/7 wakes come from webhooks.

### 1.8 Aider (about 50k stars)

**Core loop.** A chat loop that edits files directly. Every edit is auto-committed "with a descriptive commit message" in Conventional Commits form (https://aider.chat/docs/git.html). `/undo` reverts the last AI change.

**Criteria: capture and storage**
- Conventions go in CONVENTIONS.md, loaded read-only and cached with `/read`, or always loaded through `read:` in `.aider.conf.yml` (https://aider.chat/docs/usage/conventions.html).
- No spec or acceptance-criteria artifact.

**Verification**
- Auto-lint is on by default.
- `--test-cmd` with `--auto-test` runs tests after each edit and fixes on a non-zero exit (https://aider.chat/docs/usage/lint-test.html).
- The agent judges its own result (rung 2).

**Unattended running and duration**
- `--message` "will do that one thing, apply the edits to the files and then exit". `--yes` means "Always say yes to every confirmation" (https://aider.chat/docs/scripting.html).
- Shell loops over files are the documented batch pattern.
- The Python API is "not officially supported".
- No limits, exit-code semantics or cost controls are documented for unattended runs.

**Persistence**
- Git history with attribution: "(aider)" goes in the author or committer name.
- Pre-existing dirty changes are committed separately first (git.html).
- CONVENTIONS.md lives in the repo.

**Evidence (vendor dogfooding metric):** "Aider wrote 88% of the code" in v0.86.0, 79% in v0.84.0 and 21% in v0.85.0 (https://aider.chat/HISTORY.html). Public model leaderboards also exist.

**Strongest idea:** **provenance by construction**:
- every agent edit is its own attributed commit;
- human dirty changes are committed apart from agent edits;
- a public per-release share of agent-written code.

**Inference**
- Cheap, zero-agent provenance makes the evidence ledger auditable per commit.
- "Share of the factory's own merged PRs that the factory shipped" is a dogfooding metric worth tracking.

### 1.9 Factory.ai droids (docs now on docs.factory.com)

**Core loop**
- Normal, Spec and Mission modes (https://docs.factory.com/cli/user-guides/specification-mode).
  - Spec mode plans read-only.
  - An approved plan is saved to `.factory/docs/YYYY-MM-DD-slug.md`.
  - Autonomy ranges from Off to High.
- `droid exec` is one-shot and read-only by default, with `--auto` risk tiers, `--worktree`, `--session-id` and `--fork` (https://docs.factory.com/cli/droid-exec/overview).

**Criteria: capture and storage**
- Missions plan "features, milestones, and success criteria before any code is written" (https://docs.factory.com/missions/overview.md).
- "The biggest value we have found in Missions is in the planning phase" (https://docs.factory.com/missions/planning.md).

**Verification**
- "Check every change with a deterministic tool before you commit it". Exit 0 "means Droid finished, not that the task succeeded". A validator model is available, and droid-action does PR review (droid-exec page).
- Missions run "user-facing QA testing against your application to validate each feature". Validation workers run at the end of each milestone, using tuistory and agent-browser (planning page).
- Rough sizing: "total runs ≈ #features + 2 * #milestones" (planning page).

**Unattended running and duration:** Missions are "not fire-and-forget" (overview). No duration is stated.

**Persistence:** approved specs in `.factory/docs/`; sessions resumable by id.

**Evidence**
- Terminal-Bench Core v0.1.1 (80 tasks), 58.8% with Opus 4.1. The runs were self-run, five per model, and all were submitted (https://factory.com/news/terminal-bench, published 2025-09-25, fetched). Cost per task was not reported.
- A later figure of 65.2% with $4.73 per passed task appears only in secondary write-ups [S, unverified].

**Strongest idea:** **exit 0 is not success**, together with **per-milestone validation workers that drive the running app**, which keeps expensive end-to-end validation at milestone granularity rather than per task.

**Inference**
- The kernel, not the agent's exit status, decides success.
- Batching browser and app validation per milestone is a direct cost lever against HARD-51-style ceremony.

### 1.10 Devin (Cognition): playbooks, knowledge

**Core loop.** Cloud sessions run on a playbook or a prompt. The CLI's `/handoff` sends longer tasks to cloud Devin (https://docs.devin.ai/).

**Criteria: capture and storage**
- Playbook sections (https://docs.devin.ai/product-guides/creating-playbooks):
  - Procedure;
  - Specifications (postconditions);
  - Advice;
  - Forbidden Actions;
  - What's Needed From User.
- Playbooks are versioned and are moving to Skills.
- Knowledge items (a trigger plus content) are stored inside Devin, not in the repo. They are deprecated in favour of SKILL.md files in repos (https://docs.devin.ai/product-guides/knowledge).

**Verification**
- "Tasks with test suites, CI checks, or verifiable outcomes yield the best results". "Devin can test its own work by launching your app and verifying behavior in the browser" (https://docs.devin.ai/essential-guidelines/when-to-use-devin).
- Running "2+ Devins in parallel" helps find errors (playbooks page).
- Cognition: "Human review is still necessary, because code quality is not straightforwardly verifiable" (https://cognition.com/blog/devin-annual-performance-review-2025).

**Unattended running and duration**
- "if a task would take you three hours or less, Devin can most likely do it". Sessions should stay XS/S/M. Hitting usage limits repeatedly signals a task that is too big (when-to-use page).
- No maximum runtime was found.

**Persistence:** playbooks and knowledge held by the vendor, now migrating to in-repo skills.

**Evidence (vendor-reported)** (Cognition review above):
- 67% of PRs merged, against 34% a year earlier;
- "hundreds of thousands of PRs";
- security fixes in 1.5 min instead of 30 min;
- test coverage raised from 50-60% to 80-90%;
- the lesson drawn: "clear, upfront requirements and verifiable outcomes", "not mid-task requirement changes".

**Strongest idea:** the playbook as an **intake form**: postconditions, forbidden actions and what's needed from the user, all declared up front.

**Inference**
- The vendor's own conclusion (upfront requirements, no mid-task changes) is the factory's own requirement (CONTEXT.md G10, :64) stated independently.
- The move from Knowledge to repo SKILL.md is a vendor walking away from hidden memory.

### 1.11 Cursor cloud agents (now under "Grok Build")

**Rename**
- cursor.com/docs/cloud-agent now 308-redirects to https://docs.grok.com/build/agents-window/cloud-agent.
- The Cursor forum says Cursor and SpaceXSI coding products merged under "Grok Build" on 2026-11-30. Cloud agents keep working, and `@Cursor` tags become `@Build` on Dec 7 (https://forum.cursor.com/t/cursor-is-now-grok-build/179623, fetched).

**Core loop**
- An isolated VM per agent, working on its own branch and pushing for handoff.
- Agents "build, test, and interact with the changed software" and "produce screenshots, videos, and logs" (cloud-agent page).

**Criteria: capture and storage**
- AGENTS.md has a section "Cursor Cloud specific instructions" (https://docs.grok.com/build/agents-window/cloud-agent/setup).
- No spec artifact was found.

**Verification**
- Agents run tests, interact with the app and record artifacts (rung 2 with media evidence).
- Hooks live in `.cursor/hooks.json`.
- Bugbot, the separate PR reviewer (https://cursor.com/blog/bugbot-learning, 2026-04-08, fetched):
  - "resolution rate" of 78.13% over 50,310 PRs, against 52% at launch;
  - the metric is whether each comment was "addressed by the time it merged", judged by an LLM, on public repos only;
  - rules are learned from reactions, replies and human review comments, and stored in the Cursor Dashboard.

**Unattended running and duration**
- A spend limit applies; no runtime limit is stated (cloud-agent page).
- `.cursor/environment.json` plus `.cursor/Dockerfile`.
- "A failed Build doesn't replace the active Build".
- Builds keep disk state only.
- oathtool TOTP makes it possible to test logins.
- Setup is claimed to take under 10 minutes (setup page).

**Persistence:** the environment files and AGENTS.md in the repo. Bugbot rules are held by the vendor.

**Evidence:** Bugbot figures as above (vendor metric, judged by an LLM). No cloud-agent outcome data found.

**Strongest idea:** the **environment as a committed, versioned artifact where a failed build never replaces the last good one**, plus media evidence (screenshots and video) from the running app.

**Inference**
- This is A7 "environment as an artifact" (CONTEXT.md:63) with a safe-rollout rule.
- Video evidence also serves the 20-PR demo directly.
- Learning rules from PR reactions is useful, but the rules belong in repo files and lints, not a dashboard.

### 1.12 GitHub Copilot coding agent

**Core loop**
- The agent works in a cloud environment powered by GitHub Actions, where it runs tests and linters (https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent). Issue-to-PR as the entry point is unverified: it was not in the text I fetched.
- Agent Merge fixes failed Actions runs and merge conflicts.
- Automations run on a schedule or on repository events.

**Criteria: capture and storage**
- The issue text plus repo instructions.
- Copilot Memory is persistent and held by the vendor (about-coding-agent page).
- `.github/copilot-instructions.md` is unverified here: not fetched this session.

**Verification**
- The agent runs tests and linters itself (rung 2).
- "Logs do not replace your own review and testing" (about page).

**Unattended running and duration**
- Sessions have a "maximum execution time of 59 minutes" that cannot be extended (about page).
- `.github/workflows/copilot-setup-steps.yml` lives on the default branch, with timeout-minutes at most 59. If a setup step fails, the remaining steps are skipped and the agent starts anyway (https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-environment).

**Persistence:** setup workflow file in the repo. Copilot Memory is held by the vendor.

**Evidence**
- The usage-metrics API counts merged PRs created by Copilot and their median time to merge, but publishes no merge rate [S, github.blog changelog 2026-02-19].
- Community single-repo analyses report a 74.8-76.3% success rate [S].
- Cursor's comparison table puts Copilot's review "resolution rate" at 46.69% (bugbot-learning, a vendor competitor's metric).

**Strongest idea:** the setup environment as a workflow file on the default branch, with a **hard, non-extendable session cap**.

**Inference**
- Copy the hard cap, since bounded sessions plus file state is how every durable loop works.
- Reject "setup failed, start anyway": the factory must fail closed. No environment means no build and an escalation.

### 1.13 OpenAI Codex cloud tasks

**Core loop**
- The agent "runs terminal commands in a loop. It edits code, runs checks, and tries to validate its work" (https://learn.chatgpt.com/docs/environments/cloud-environment).
- Each task "can keep working while your computer is asleep" (https://learn.chatgpt.com/docs/cloud).

**Criteria: capture and storage**
- AGENTS.md supplies lint and test commands; its scope is its directory tree (https://openai.com/index/introducing-codex/).
- No spec artifact.

**Verification**
- codex-1 "can iteratively run tests until it receives a passing result". Work is checked through "citations, terminal logs and test results". Manual review stays "essential" (introducing-codex).
- Code review matches stated intent to the diff. The cloud agent takes browser screenshots (https://openai.com/index/introducing-upgrades-to-codex/).

**Unattended running and duration**
- At launch, tasks took 1-30 min (introducing-codex).
- GPT-5-Codex worked "independently for more than 7 hours" (upgrades post).
- Environment rules (cloud-environment page):
  - setup and maintenance scripts;
  - containers cached for up to 12 h;
  - agent internet access off by default;
  - secrets available only to setup scripts.

**Persistence:** AGENTS.md and the environment config. Each task is otherwise stateless.

**Evidence (vendor-reported)** (upgrades post):
- "93.7% fewer tokens" on the bottom 10% of turns;
- caching cut median completion time by 90%.

**Strongest idea:** **evidence-cited reports** (each claim backed by a terminal-log or test citation), plus the **secrets-only-at-setup, network-off-at-agent-time** split.

**Inference**
- A PR body whose every claim links to an evidence file is mechanically checkable at zero agent cost.
- Network-off at agent time is the cheap version of "seam: suite passes with network off" (CONTEXT.md:60).

## 2. Cross-stack table

The **Evidence** column uses four grades:

| Grade | Meaning |
|---|---|
| I | independent and controlled |
| V | vendor-reported or self-run |
| A | anecdote |
| N | nothing published that I found |

| Stack | Core loop | Criteria artifact (where) | Verify rung | Unattended span / limits | Persists across sessions | Evidence |
|---|---|---|---|---|---|---|
| Superpowers | brainstorm, spec, plan, SDD (implement, review, fix) | design doc + plan with per-task verification steps, committed under docs/superpowers/ | 3 (+ red-green revert check) | "a couple hours"; 4 stop conditions; serial implementers | progress.md ledger with identity line + Ruling lines; git log | V (small internal evals); no end-to-end |
| spec-kit | constitution, specify, plan, tasks, implement, converge | spec.md (stories, FR-###, SC-###, NEEDS CLARIFICATION), constitution.md | none at runtime; analyze/converge are LLM reads | not designed for it; human reviews each step | feature dirs; 4 persistence models, none default | N (A: duplicate code, non-determinism) |
| Kiro | requirements or bug analysis, design, tasks in waves | requirements.md (EARS), bugfix.md (unchanged behaviour), steering/*.md | 3 (verification agent); PBT optional, IDE-only | autonomous agent "hours or days", 10 concurrent tasks, weekly limits | steering, specs, hooks in repo; web learnings held by vendor | N (A: over-spec) |
| Ralph | bash or Stop-hook loop, fresh context each pass | specs/*, IMPLEMENTATION_PLAN.md, prd.json | 1 (passes:true / promise string) up to 2 (backpressure) | unbounded by default; about $10/h | plan file, progress.txt, AGENTS.md, git | A |
| OpenHands | SDK loop; factory = triage, dev, review, watchdog on cron | acceptance criteria on the issue; label = state | 4 (goal judge) and 5 (watchdog) | cron every 5 min, indefinite; goal max 10 iterations | AGENTS.md, skills, MEMORY.md (about 6k cap), GitHub statuses | V (53% SWE-bench V 2024; 6-PR demo) |
| Agent OS | shape-spec in plan mode; host agent builds | `agent-os/specs/<timestamp-slug>/`, standards/ + index.yml, product/ | final check only (verifiers removed in 2.1) | not documented | product, standards, specs folders | N |
| Amp | thread in an orb; handoff; Ship | AGENTS.md hierarchy, glob-scoped | 2 + read-only Oracle; base-branch differential at Ship | orbs run with laptop closed; automations (30 s handlers, unsigned webhooks) | AGENTS.md; threads held by vendor; thread-ID commit trailer | N |
| Aider | chat edit loop with auto-commit | CONVENTIONS.md (read-only) | 2 (auto-lint, auto-test) | one-shot --message; shell loops; no limits documented | git with attribution; conf file | V (88% self-written release) |
| Factory droids | Spec, Mission or exec modes | .factory/docs/ approved plans; Mission success criteria per milestone | 3 (validation workers per milestone; validator model) | Missions "not fire-and-forget"; exec one-shot | .factory/docs, session-id resume | V (58.8% Terminal-Bench, self-run) |
| Devin | cloud session on playbook or prompt | playbook: Procedure, Specifications, Forbidden, Needed From User | 2 (+ parallel Devins; browser self-test) | "three hours or less" rule of thumb | playbooks and Knowledge held by vendor, moving to repo SKILL.md | V (67% merged) |
| Cursor / Grok Build cloud | VM per agent, own branch, push | AGENTS.md cloud section | 2 with screenshots and video; Bugbot reviewer | spend limit; no runtime cap stated | environment.json + Dockerfile; Bugbot rules in dashboard | V (Bugbot 78%, judged by LLM) |
| Copilot coding agent | issue to Actions session to PR; Agent Merge | issue + instructions; Copilot Memory | 2 | 59-min hard cap; setup failure does not stop the agent | copilot-setup-steps.yml; Memory held by vendor | N (search-summary leads only; no official rate) |
| Codex cloud | container loop: edit, run checks, validate | AGENTS.md (commands) | 2 with cited logs; intent-vs-diff review | 1-30 min at launch; over 7 h claimed; works while laptop asleep | AGENTS.md; env scripts; 12 h container cache | V |

## 3. Cross-stack patterns (inferences, each grounded in the sections above)

- **P1. Recall moved into repo files.** Several vendors have dropped hidden memory or are adding in-repo files beside it:
  - Devin deprecated Knowledge for repo SKILL.md (1.10);
  - OpenHands replaced microagents with skills and AGENTS.md (1.5);
  - Kiro, Amp, Codex and Cursor all read AGENTS.md.

  Hidden stores remain at Copilot Memory, Kiro Web learnings and Bugbot dashboard rules. What they hold is documented as preferences and learnings, not approved criteria. Where the Kiro autonomous agent stores its criteria is undocumented (open question 2). This supports keeping criteria as files and evidence rather than vector recall (CONTEXT.md G1).
- **P2. Durable autonomy means bounded sessions plus state in files plus external wakes.** Session lengths:

  | Stack | Session length |
  |---|---|
  | Copilot | 59 min |
  | Devin | about 3 h |
  | Codex | 1-30 min, up to over 7 h |
  | Superpowers | a couple of hours |

  Every multi-day loop relaunches fresh and reads files: Ralph, the SDD ledger, the OpenHands cron, Amp automations. The factory's 24/7 design should assume sessions die and that recovery comes only from the ledger.
- **P3. Criteria formats converged; implicit requirements did not.**
  - Explicit criteria: G/W/T or EARS, numbered SC/FR, clarification markers, postconditions.
  - Implicit requirements: idempotency, blast radius, seams and the rest appear nowhere as compiled checks.
  - The nearest attempts:
    - Kiro's properties (optional, IDE-only);
    - Ralph's "Single sources of truth, no migrations/adapters" and "no placeholders", written as prompt prose;
    - spec-kit's constitution (rated CRITICAL by an LLM read).
- **P4. Independent verification is rare; zero-agent merge gates are rarer.** Hosted agents verify themselves (rung 2). Only OpenHands' recipe (zero-agent) and pstack (agent swarm; "no owner merges on its own verdict", CONTEXT.md:54) separate "who merges" from "who built".
- **P5. Ceremony backlash.**
  - Agent OS subtracted orchestration and verifiers.
  - Superpowers documents its own most expensive failures.
  - Factory says planning, not execution scaffolding, gives "the biggest value".
  - Kiro over-specifies small bugs.

  Together with HARD-51, the pattern is: put effort at criteria time and in zero-agent gates, and keep the build path lean.
- **P6. Metrics are vendor-defined and not comparable.** Merge rate (Devin), LLM-judged comment resolution (Bugbot), share of self-written code (Aider) and self-run benchmark scores (Factory) all measure different things. None measures intent fidelity over weeks or regressions caused by agents.
- **P7. Event-driven wakes are standard, but signing is not.** OpenHands verifies HMAC; Amp says it "does not verify signatures". For a factory that wakes on webhooks, an unsigned wake is an injection path into an autonomous agent.

## 4. Adopt / adapt / reject for the factory

Placement rule, derived from HARD-51 (inference):
- An idea is **adopted** only if it has a cheap mechanised home:
  - at criteria time (the human is present, paid once per ticket); or
  - with zero agents (kernel, hook, CI or merge queue).
- Ideas that add agent turns to every PR are **adapted** down to the smallest form that keeps the guarantee.
- Ideas that break a CONTEXT conclusion are **rejected**.

### 4.1 Strongest idea per stack, with verdict

| # | Stack | Strongest idea | Verdict | Where it lands | When / cost per PR |
|---|---|---|---|---|---|
| 1 | Superpowers | Rulings, not stalls + four stop conditions + identity-lined ledger trusted over memory | ADOPT ledger, rulings and stop list; ADAPT review and fix loop | Kernel ledger rows (ruling, completion line with commit range); the stop list becomes the kernel escalation triggers | Zero-agent (writing a row) |
| 2 | spec-kit | Criteria-quality gate: SC-### measurable criteria, [NEEDS CLARIFICATION], "unit tests for English", analyze (untestable = HIGH, constitution conflict = CRITICAL) | ADOPT | Intake: a criterion with no named oracle cannot be frozen; open clarification markers block "ready" | Criteria time, once per ticket |
| 3 | Kiro | EARS criteria that map one-to-one to tests + bugfix "unchanged behaviour" + properties derived from requirements | ADOPT EARS and unchanged behaviour; ADAPT properties | Unchanged-behaviour field compiles to the old==new differential; implicit-catalogue words (idempotent, invariant) compile to property tests at freeze | Criteria time + zero-agent differential in CI |
| 4 | Ralph | Fresh context per iteration, state only in files, acceptance-driven backpressure | ADOPT loop shape and backpressure; REJECT self-attested completion | The loop driver re-reads the ledger each wake; required tests are derived and frozen before build; "done" is a kernel verdict | Build time, but replaces ceremony instead of adding it |
| 5 | OpenHands | Zero-agent watchdog: merge only the exact head with independent acceptance statuses + green CI; re-accept after any change; goal judge fails closed | ADOPT (core of the 10,000/month shape) | Merge queue or required status checks keyed to the head SHA; an unparseable verdict means fail | Zero-agent |
| 6 | Agent OS | Standards with their why; subtract scaffolding models no longer need | ADAPT why-standards into the implicit catalogue; ADOPT the subtraction as a design rule; REJECT removing the oracle | Catalogue entries record rule + why + check; quarterly "what can we delete" review against ceremony share | Criteria time / maintenance |
| 7 | Amp | A failing test is ignored only if it also fails on base | ADOPT | Merge-queue check: red at head and green at base blocks; red at both is logged as pre-existing | Zero-agent (one base run, cacheable) |
| 8 | Aider | Every agent edit is its own attributed commit; human dirty changes committed apart | ADOPT | Commit trailers carrying ticket, run id and evidence id; kernel refuses an unattributed agent commit | Zero-agent |
| 9 | Factory droids | Exit 0 is not success; per-milestone validation workers drive the running app | ADOPT exit rule; ADAPT validation to per-milestone | Kernel derives success only from evidence; browser and app validation batched per milestone or release train, not per PR | Build time, amortised |
| 10 | Devin | Playbook as intake form: postconditions, forbidden actions, what's needed from the user | ADOPT | Ticket schema fields; forbidden actions compile to PreToolUse deny rules; "needed from user" must be empty before ready | Criteria time + zero-agent hook |
| 11 | Cursor / Grok Build | Environment as a committed artifact; a failed build never replaces the active one; media evidence | ADOPT | Env definition versioned; promotion only after a doctor check passes; screenshots and video stored as evidence | Zero-agent (env CI) + build time for media |
| 12 | Copilot | Hard, non-extendable session cap; setup steps as a default-branch workflow | ADOPT cap; REJECT "setup failed, start anyway" | Kernel wall-clock and budget cap per session, then resume from the ledger; setup failure means escalation | Zero-agent |
| 13 | Codex | Evidence-cited reports; secrets only at setup, network off at agent time | ADOPT | PR body linter: every claim cites an evidence file or log line; agent-phase egress off by default | Zero-agent lint + env config |

### 4.2 Further items

**ADOPT**
- **Red-green revert check** as the "verify the verifier" step for frozen oracles (superpowers verification-before-completion SKILL.md:84). It runs once per oracle at freeze time; it is not repeated on every iteration.
- **Fail-closed parsing** of any judge output (OpenHands convo-goal).
- **Signed webhooks only**, using HMAC like OpenHands. Amp's unsigned design is the counter-example.
- **Append-only gap analysis** (spec-kit converge.md:73-83), re-implemented as a kernel query over the criteria ledger: a criterion with no fresh passing evidence at HEAD becomes a ticket. This is drift control across weeks without an LLM read.

**ADAPT**
- **Superpowers' per-task review and 5-round fix loop.**
  - Keep: the independent verifier on the exact head, and model escalation only after repeated failure (fix-loop.md:29-34).
  - Drop: a reviewer on every task. Verify once per PR at the head.
  - Also drop the prose orchestration that produced the 42k-char dispatches (SDD :220-224).
- **Kiro steering inclusion modes** become path-scoped `.claude/rules`, already supported by Claude Code (CONTEXT.md:48).
- **Learning from PR comments** (Kiro Web, Bugbot) becomes a repo file plus pstack's "advice repeated twice becomes a lint" (CONTEXT.md:56; pstack-dump.md:368). The vendor dashboard is replaced by `git`.
- **OpenHands MEMORY.md tiers** are fine for preferences. Criteria and principles must never sit under a cap that drops the oldest lines.
- **Devin's parallel same-playbook runs** can be used only as a disagreement detector on high-blast-radius tickets, never by default (cost).
- **LLM-as-judge** (Ralph's llm-review, the OpenHands critic) is allowed only for criteria that have no deterministic oracle, such as tone or visual taste. It must be binary, fail closed, and run on a different model family from the builder (pstack, CONTEXT.md:53).

**REJECT**
- **Self-attested completion**: snarktank prompt.md:15, ralph.sh:99, and the exact promise string in ralph-loop. Rung 1 lets slop pass.
- **Removing verification as "bloat"** (agent-os CHANGELOG.md:71, :125-133). Removing ceremony is right; removing the oracle is not.
- **Hidden vendor memory as the record of intent**: Devin Knowledge, Copilot Memory, Kiro Web learnings, Bugbot dashboard rules. This conflicts with CONTEXT.md G1.
- **Human review between build steps** (spec-kit README.md:107). This conflicts with "nothing waits on the human mid-build" (CONTEXT.md:64). Human approval of the design doc at criteria time, as in superpowers brainstorming :270, is compatible.
- **Unbounded loops that skip permissions without a sandbox.** ralph-loop's `--max-iterations` defaults to unlimited (README.md:60); snarktank runs `--dangerously-allow-all` (ralph.sh:92).
- **Continuing after a failed environment setup** (Copilot customize-the-agent-environment).
- **Spec inflation**: 16 acceptance criteria for a small bug (Kiro, per martinfowler.com). The size of the criteria must scale with blast radius.

## 5. Against pstack (inference, checked against the scratch copy of pstack's docs)

pstack sources here are CONTEXT.md:50-57 and `scratchpad/pstack-dump.md`, a scratch copy of the pstack README and guide from github.com/cursor/plugins.

**pstack already holds several of the best ideas above:**
- a finish condition as checks (pstack-dump.md:703), like Ralph's backpressure and Factory's success criteria;
- an exact-head verifier swarm, with a fresh check after every later change (pstack-dump.md:88), close to the OpenHands watchdog;
- a decision log and a morning audit by a different model family (CONTEXT.md:53), close to Superpowers' rulings and a stronger Amp Oracle;
- a verification skill per app, with a feature map and a daily maintenance audit (pstack-dump.md:156-157, :755, :782), like Cursor's environment and media evidence;
- lessons encoded as structure: repeated advice becomes "a lint, metadata flag, runtime check, or script" (pstack-dump.md:368). `/correct` keeps a table pairing each rule with what enforces it (:589-616).
- **Correction to CONTEXT.md:50.** pstack does run in Claude Code, through an adapter, as `/pstack:poteto-mode`. Cursor-only steps "such as bugbot or automations" are skipped there (pstack-dump.md:33-35).

**So "adopt the best of the other stacks" alone does not beat pstack.** On the evidence read, three gaps remain that no surveyed stack fills, and that pstack's docs do not show filling:

1. **A persistent, per-ticket criteria ledger.** Each approved criterion is tied to a frozen oracle and to fresh evidence at HEAD, and gaps are re-derived by a query. pstack's nearest piece is per-check "the commit where the check last matched" in its formal verification skill (pstack-dump.md:810). spec-kit's converge is an LLM read with no git.
2. **The implicit-requirement catalogue compiled to checks at intake, for every ticket.** pstack turns *observed repeated mistakes* into lints after the fact (:589-616). Kiro derives properties from explicit requirements. Neither compiles named implicit requirements (idempotent, blast radius, seam) before the code exists.
3. **A zero-agent merge decision plus event wakes inside Claude Code.**
   - Merge: pstack's autopilot-full verifies with a swarm of agents (:88), and its Babysit playbook "never merges, even with everything green" (:844).
   - Wakes: its automations are among the Cursor-only steps skipped in Claude Code (:33).
   - OpenHands' watchdog is the only zero-agent merge precedent found.

These three are what the 20-PR showcase must exercise for the factory to have a reason to exist (CONTEXT.md:66):
- a requirement change midway;
- a regression in untouched code several PRs later;
- an implicit requirement nobody restated;
- webhook-driven wakes with no human present.

## 6. Open questions

1. **Does any stack measure intent drift or agent-caused regressions over weeks?** I found none. Is there a public multi-week benchmark we could reuse instead of building B4?
2. **Kiro autonomous agent.** Where does it store the requirements and acceptance criteria it defines? Is its "verification agent" independent: a different model, or no access to the builder's context? Neither is documented.
3. **OpenHands software-factory recipe.** Is it used in production beyond the airbnb-clone and box-clone demos? Its watchdog semantics are the closest precedent for our merge gate.
4. **Copilot coding agent.** Is there any official merge or acceptance rate? Only counts and time-to-merge are exposed [S].
5. **Grok Build and pstack.**
   - Will the cloud-agent docs and the `.cursor/` environment file conventions survive the rename?
   - Which pstack steps degrade in its Claude Code adapter beyond bugbot and automations (pstack-dump.md:33)? That decides what "pstack" means in the comparison arm.
6. **Superpowers.** What do the superpowers-evals results (Quorum, Gauntlet) show, if published?
7. **Ralph-loop Stop hook under `claude -p`.** Does it fire headless? CONTEXT.md:48 says Stop in -p is undocumented. This matters if the factory reuses the Stop-hook loop instead of an external driver.
8. **Cost per accepted PR.** No stack publishes it. The Register's figure of about $10/h for Ralph is the only rate found. What should the factory's target be, given HARD-51's $28.19 for 46 tasks?
9. **Factory Missions.** Do validation workers use a different model from the implementers? Not stated.

Continued in [other-stacks-sources.md](other-stacks-sources.md): unreachable sources and method.
