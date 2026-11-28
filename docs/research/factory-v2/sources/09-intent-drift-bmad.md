# Stream 09 - Intent drift across sessions, and what BMad offers for intent (RQ4)

- Stream: RQ4. The owner's position, treated here as a hypothesis rather than a settled fact:
  intent is the core of the work. A spec captures intent at the start, but intent drifts
  through later prompts that nobody writes down. So intent has to be tracked, aligned and
  verified continuously across a long session.
  - Part A covers the BMad Method: v6.12 stable and the v7 preview alpha.
  - Part B covers the evidence on drift, ledger-like mechanisms, continuous checking, and
    what Claude Code itself provides.
- Date: 2026-11-27
- Sources fetched and read: 32.
  - 25 were read in depth: a full doc page, a full skill file, or a full HTML paper.
  - 7 were read at abstract level only and are marked "abstract only" below.
  - Source 19 was fetched in full, but only selected sections were read.
  - Search snippets were used only to find pages and are not counted.
- Cross-references that are not counted here:
  - Plan-file and compaction behaviour comes from stream 01 (`01-claude-code-platform.md`).
  - The BMad README was first noted in stream 05 (#34).
- Version status checked on the fetch date:
  - The latest GitHub release is v6.12.4 (2026-10-14).
  - v7 has no release yet. The README calls it a "preview alpha" on the main branch, with
    skills and docs that change often.
  - The repo shows about 55.8k stars.
  - On npm, `bmad-method` has `latest` at 6.12.4 and `next` at 6.12.3-next.1.
  - The README and install page still give a v7 ETA of "mid-November 2026". That date has
    passed without a release.

All numbers are attributed to the page that showed them. Text is paraphrased, with at most
one short quote per source.

---

## Part A - BMad Method (v6.12 stable, v7 preview)

### 1. BMAD-METHOD README
- https://github.com/bmad-code-org/BMAD-METHOD · BMad Code org · fetched 2026-11-27 · project README
- Key points:
  - The delivery loop is clarify, plan, build and verify, then learn and adjust. The amount of
    process is sized to the work.
  - Durable context lives in briefs, specs and architecture documents.
  - Two release lines exist: v6.12 is stable and frozen except for bug fixes. v7 is a preview
    alpha installed as skills.
  - Optional modules:
    - Test Architect.
    - Toolsmith, which includes an eval skill.
    - Founder.
    - BMad Loop, which builds, verifies and retros a whole epic unattended.
- Evidence: Project self-description only. No outcome data.
- Relevance: Shows BMad treats intent capture as a document pipeline. Verification against
  intent is a late addition, described under sources 2 and 6.

### 2. CHANGELOG.md (v6.11.0 to Unreleased v7)
- https://github.com/bmad-code-org/BMAD-METHOD/blob/main/CHANGELOG.md · BMad maintainers · v6.11.0 2026-08-09, v6.12.0 2026-09-03, Unreleased · changelog
- Key points:
  - v6.11, the build loop:
    - Quick Dev became Build, the single implementation loop.
    - The create-story / dev-story pair was deprecated, so the old "story context" step is
      gone. My reading, not the changelog's: the spec and plan now carry that context.
    - The core shrank from 14 skills to 8.
  - v6.11, Intent Alignment Auditor (#2560):
    - A fourth default review layer in Build Auto. It receives the verbatim invocation
      intent alongside the diff.
    - Planning can halt when the intent is ambiguous.
    - Only the intent, never the spec's own scope wording, can justify deferring a finding.
    - The post-implementation acceptance-criteria checkbox ritual was removed in the same
      release. My reading, not the changelog's: review lenses and the matrix coverage audit
      take over that role.
  - v6.11, Verification-gap reviewer (#2535):
    - It asks whether any test would fail if a given behaviour broke.
    - The changelog says a blind validation on seven real commits from a production HIPAA
      platform surfaced shipped regressions.
  - v6.11, matrix coverage audit (#2554): every row of an I/O and edge-case matrix needs a
    covering test that actually ran.
  - v6.11, the adversarial reviewer (#2675):
    - A/B pilots found that the "cynical, jaded reviewer" persona made no difference.
    - Requiring at least ten concrete findings did make a difference.
  - v6.11, sprint planning: now opens with a PASS/CONCERNS/FAIL readiness gate.
  - v6.11, retrospective: became evidence-based, including spec reconciliation and
    pattern-divergence checks.
  - v7 Unreleased:
    - Sofia the Product Owner (`bmad-agent-po`) replaces spec, ticket and correct-course.
    - `bmad-ingest` turns transcripts, chat or email threads, and voice memos into actionable
      notes.
    - `bmad-deep-recon` answers questions about a repo with a citation for every claim.
- Evidence: Maintainer claims. The HIPAA validation and the A/B pilot are self-reported,
  with no data published in the changelog.
- Relevance: Within about three months BMad moved from tick-box acceptance criteria toward
  checking the diff against the verbatim intent. That move is the factory's question.

### 3. Build a change (bmad-build guide)
- https://github.com/bmad-code-org/BMAD-METHOD/blob/main/docs/build/build-a-change.md · BMad maintainers · fetched 2026-11-27 · official docs
- Key points:
  - Build accepts any input: a ramble, an issue or a ticket. It resolves intent from
    evidence first.
  - Points it cannot resolve become open questions on a finished design. The docs say this
    is not an interview held before work starts.
  - Routing reports three facts:
    - intent gaps (what the user did not say but would notice in the result)
    - irreversible actions
    - footprint
  - A clean design takes a light path. A flagged design gets a full plan, with its questions
    answered before approval.
  - Scope rules:
    - One session serves one goal, about 500 lines of code, in a fresh chat.
    - Extra goals go to `deferred-work.md`.
    - If a change mid-flight is significant, Sofia replans.
  - Review is triage:
    - Wrong code from a weak plan is regenerated from the plan.
    - A wrong plan from a wrong goal is regenerated from the goal.
- Evidence: Design rationale only.
- Relevance:
  - BMad's answer to drift is to bound the session to one goal and restart, not to track
    drift inside a long session.
  - "Intent gap" as a routing fact is directly reusable.
  - One quote: "Human attention is by far the most expensive resource".

### 4. Define requirements and a specification
- https://github.com/bmad-code-org/BMAD-METHOD/blob/main/docs/plan/define-requirements-and-a-specification.md · BMad maintainers · fetched 2026-11-27 · official docs
- Key points:
  - The PM agent writes the PRD: capabilities, and functional requirements with stable IDs.
  - The PRD's update mode reconciles it with a change signal. It surfaces conflicts before
    applying anything.
  - The PO agent writes the Requirements and Constraints sections of a ticket file.
    - Each `R<n>` names its source.
    - She is the only writer. Lines are derived from a memory log, so hand edits are
      overwritten.
  - When an input changes, the ids are kept. Entries whose coverage cites a changed id are
    flagged as stale.
  - Assumptions and open questions are listed for the user.
  - Working modes:
    - The Fast path tags guesses `[ASSUMPTION]`.
    - The coaching path goes section by section.
- Evidence: Design only.
- Relevance: Stable requirement ids plus stale-link detection is the closest existing design
  to a living spec that absorbs changes without losing traceability.

### 5. bmad-agent-po references: spec.md and replan.md (v7)
- https://github.com/bmad-code-org/BMAD-METHOD/tree/main/skills/method/bmad-agent-po/references · BMad maintainers · fetched 2026-11-27 · skill source
- Key points:
  - The memory log (`.memlog.md`):
    - It is append-only, one line per entry, written through a script.
    - Entry types: decision, constraint, requirement, assumption, question, direction, note
      and event.
    - A later entry supersedes an earlier one.
  - Conflict handling:
    - New input, or a source that changed since it was last cited, is read against the log.
    - Each disagreement is put to the user as either fix (a new log entry) or ignore (a
      recorded decision).
    - The file says disagreements are "never settled silently".
  - Replan steps:
    1. Name the change and its evidence.
    2. Say whether the requirement changed or only the delivery.
    3. Re-run spec, keeping ids.
    4. Re-slice the work.
    5. Drop what no longer belongs.
    6. Write a dated Decision line.
  - Nothing already built is rewritten, and no separate proposal file is produced.
- Evidence: Skill instructions only. No evaluation was published.
- Relevance:
  - This is a working typed intent ledger. Its type list is close to the owner's
    requirement / change / clarification / preference / no-op scheme.
  - It is fed at planning time from documents and transcripts, not from every chat prompt.

### 6. bmad-build step files: clarify-and-route, review, Build Auto review, claims-check
- https://github.com/bmad-code-org/BMAD-METHOD/tree/main/skills/method/bmad-build · BMad maintainers · fetched 2026-11-27 · skill source
- Key points:
  - Intent sources, in order: the explicit argument, then the last few human messages, then
    the ticket tree, then asking the user.
  - Once approved, the intent sits in a frozen block: `<frozen-after-approval>` in Build and
    `<intent-contract>` in Build Auto.
  - Every review lens receives the verbatim intent.
  - Triage classes:
    - `intent_gap`: the root cause is in the frozen intent. Build reverts and goes back to
      the human. Build Auto halts as blocked and saves the attempted change as a patch.
    - `bad_plan`: the plan is amended, with a change log of what to keep.
    - `patch`, `defer` and `reject`.
  - More than five loop-backs escalates.
  - Claims-check treats the plan as testimony, not evidence. Each claim is tested against
    the code.
- Evidence: Skill instructions only.
- Relevance:
  - The `intent_gap` versus `bad_plan` split is a clean way to tell intent drift from
    execution error.
  - The saved patch shows which reading of the intent was built.
  - The quote: a plan is "testimony, not evidence".

### 7. Autonomous development loops
- https://github.com/bmad-code-org/BMAD-METHOD/blob/main/docs/build/autonomous-development-loops.md · BMad maintainers · fetched 2026-11-27 · official docs
- Key points:
  - Unattended runs stop as blocked on `unclear intent` or `intent gap`.
  - The intent-gap patch is evidence for repairing the intent, not for shipping.
  - The plan carries an immutable intent-contract block.
- Evidence: Design only.
- Relevance: For unattended work, BMad halts on intent problems rather than guessing.

### 8. bmad-correct-course (v6.12 branch): SKILL.md and checklist.md
- https://github.com/bmad-code-org/BMAD-METHOD/tree/V6.12/src/bmm-skills/ship/bmad-correct-course · BMad maintainers · v6.12 · skill source
- Key points:
  - Produces a Sprint Change Proposal after a significant change during a sprint.
  - The checklist names the trigger type:
    - technical limitation
    - new stakeholder requirement
    - misunderstanding of the original requirements
    - strategic pivot
    - failed approach
  - It then assesses the impact on epics and checks conflicts with the PRD, architecture and
    UX.
  - It halts if there is no trigger or no evidence.
- Evidence: Skill instructions only.
- Relevance:
  - The trigger taxonomy is a useful classifier for large changes.
  - The flow is manual and heavy, and runs only when asked. v7 replaces it with Sofia's
    lighter replan (source 5).

### 9. Theory of project context
- https://docs.bmad-method.org/existing-codebases/theory-of-project-context/ · BMad docs site · fetched 2026-11-27 · official docs
- Key points:
  - Keep the always-loaded AGENTS.md block small and verified.
  - Intent, policy and rejected approaches cannot be recovered from source code.
  - Always-loaded short rules beat optional retrieval. A pointer needs an observable
    trigger.
  - Where things belong:
    - Rationale and rejected options go in initiative or epic files.
    - Aspirational state goes in tickets.
  - A working rule stays until a tool enforces it.
- Evidence: Design rationale.
- Relevance: Shows where durable intent should live, and that code alone cannot tell you
  intent.

### 10. Run multi-agent discussions (party mode)
- https://github.com/bmad-code-org/BMAD-METHOD/blob/main/docs/customize/run-multi-agent-discussions.md · BMad maintainers · fetched 2026-11-27 · official docs
- Key points:
  - Installed persona agents (PM, architect, developer and others) discuss a topic in
    character while the user steers.
  - Modes: session, subagent, agent team and auto.
  - Used for tradeoffs, brainstorming and retros.
- Evidence: None.
- Relevance: Records nothing about intent. For an intent layer it is ceremony.

### 11. Break work into stories and track it
- https://github.com/bmad-code-org/BMAD-METHOD/blob/main/docs/plan/break-work-into-stories-and-track-it.md · BMad maintainers · fetched 2026-11-27 · official docs
- Key points:
  - The plan owns status and baseline.
  - Its Replan section matches source 5: name the change, re-spec with ids kept, re-slice,
    and record a decision.
- Evidence: Design only.
- Relevance: Confirms that the replan is the v7 path for mid-implementation change.

### 12. Choose a planning path
- https://github.com/bmad-code-org/BMAD-METHOD/blob/main/docs/plan/choose-a-planning-path.md · BMad maintainers · fetched 2026-11-27 · official docs
- Key points:
  - Planning starts from the intent: what should be true when the work is done.
  - Ceremony scales with how well defined that intent is.
- Evidence: Design only.
- Relevance: Treats intent as an end-state description, which maps to acceptance examples.

### 13. Design UX and architecture
- https://github.com/bmad-code-org/BMAD-METHOD/blob/main/docs/plan/design-ux-and-architecture.md · BMad maintainers · fetched 2026-11-27 · official docs
- Key points:
  - The architecture spine records only the decisions that would conflict if two agents
    chose differently. Each gets a stable ID that tickets cite.
  - An epic spine inherits its parent's decisions.
  - Named failure modes:
    - deciding the API "as we go"
    - documenting every minor choice
    - writing the spine once and never updating it
  - The readiness gate checks that stories do not depend on undecided items.
- Evidence: Design only.
- Relevance: Architecture is a second intent channel, holding cross-cutting decisions. It
  also uses stable ids and must be kept current.

## Part A addendum - installing BMad in this repo for the design phase

The installer was not run. Everything below comes from the official docs and the
installer source.

### 31. How to Install BMad (v7 preview, main branch)
- https://github.com/bmad-code-org/BMAD-METHOD/blob/main/docs/start/install-bmad.md · BMad maintainers · fetched 2026-11-27 · official docs
- Key points:
  - Install for v7 preview (two commands, through the Skills CLI):
    - `npx skills add bmad-code-org/BMAD-METHOD/skills/core-tools --skill '*'`
    - `npx skills add bmad-code-org/BMAD-METHOD/skills/method --skill '*'`
  - The page says the Skills CLI "still asks which coding tools to install to".
    - It documents no non-interactive tool flag.
    - Selecting individual skills with repeated `--skill` flags is documented.
  - Prerequisites: uv, Node.js, npm and Git.
  - Then ask the `bmad` skill to run `bmad setup` inside the coding tool.
  - Files written:
    - Skills go into the coding tool's skill directory.
    - `bmad setup` writes the shared runtime and module scripts under `_bmad/`.
    - Customizations go under `_bmad/custom/`.
    - Documents and tickets go to `_bmad-output/`.
  - Updates: `bmad setup` runs `npx skills update`, then refreshes the project.
  - Security scanners in the Skills CLI rate some BMad skills Med or High risk. The doc says
    this is deliberate behaviour:
    - running `uv run` on scripts in `_bmad/scripts/`
    - activation steps from customization files
    - reading third-party text
  - No uninstall procedure is documented for v7.
- Evidence: Official docs.
- Relevance: The v7 path writes into `.claude/skills` only through the generic Skills CLI.
  Inferred from source 32's Claude Code target; the v7 page does not name the directory.
  Unattended install is not documented, and v7 is alpha.

### 32. How to Install BMad (v6.12 stable) and installer source
- https://github.com/bmad-code-org/BMAD-METHOD/blob/V6.12/docs/start/install-bmad.md, plus `tools/installer/ide/platform-codes.yaml` and `tools/installer/commands/uninstall.js` on the V6.12 branch · BMad maintainers · v6.12 (npm latest 6.12.4) · official docs and source
- Key points:
  - Install: `npx bmad-method install`.
    - Needs Node.js 20.12+. uv is needed by `bmad-build` and `bmad-build-auto`; if it is
      missing, the installer only warns.
    - Prerelease builds use `npx bmad-method@next install`.
  - Headless install for Claude Code is documented:
    `npx bmad-method install --yes --modules bmm --tools claude-code`.
    - `--help` and `--list-tools` show the current flags and tool ids.
  - Files written:
    - The Claude Code target directory is `.claude/skills`, or `~/.claude/skills` for a
      global install (from `platform-codes.yaml`).
    - The project gets a `_bmad/` directory with configuration and scripts.
    - The installer warns about stale `bmad-*` entries in legacy command directories left by
      older versions.
  - Uninstall: `npx bmad-method uninstall`, with options `-y/--yes` and
    `--directory <path>`.
    - By default it removes the modules and data in `_bmad/` and the IDE integrations.
    - It keeps the user-artifact output folder unless that is selected.
    - `--yes` removes everything except the artifacts without prompting.
- Evidence: Official docs and installer source code.
- Relevance:
  - For a design-phase trial in this repo, v6.12 is the only line with a documented
    non-interactive Claude Code install and a documented uninstall.
  - Its footprint is `.claude/skills/bmad-*`, `_bmad/`, and the output folder.

## Part B - Drift across multi-turn sessions

### 14. LLMs Get Lost In Multi-Turn Conversation
- https://arxiv.org/abs/2505.06120 · Laban, Hayashi, Zhou, Neville · 2025-05-09 · research paper (full HTML read)
- Key points:
  - Setup: 15 LLMs, six tasks including code and database work, and over 200,000 simulated
    conversations. The instruction is split into shards revealed turn by turn.
  - Overall drop:
    - Average performance falls 39% from fully specified to sharded.
    - Concatenating the shards into one turn keeps 95.1% of full performance, so the loss
      is not about missing information.
    - Aptitude drops about 16%, but unreliability rises 112%.
  - Causes:
    - verbose answers
    - premature final solutions
    - wrong assumptions that persist
    - over-reliance on earlier attempts
  - Even two-shard conversations degrade.
  - Restating all prior user turns helps only partly. Full / concat / sharded / recap /
    snowball scores:

    | Model | Full | Concat | Sharded | Recap | Snowball |
    |---|---|---|---|---|---|
    | GPT-4o-mini | 86.8 | 84.4 | 50.4 | 66.5 | 61.8 |
    | GPT-4o | 93.0 | 90.9 | 59.1 | 76.6 | 65.3 |

  - Lowering temperature does not fix it.
  - Advice to users: consolidate the requirements and start a new chat.
- Evidence: Large and controlled, but the users are simulated.
- Relevance:
  - Strong evidence that intent spread across turns is the problem.
  - Restating intent recovers part of the loss.
  - It also supports consolidate-and-restart over tracking within the session.
  - Quote: an average drop of "39% across six generation tasks".

### 15. LLMs Get Lost in Evolving User Intent
- https://arxiv.org/abs/2607.20734 · Tack, Laban, Neville · 2026-07-22 · research paper (full HTML read; the companion Microsoft Research page was also read and is not counted separately)
- Key points:
  - Intent is modelled as a structured state: a function plus argument slots.
  - Users send only the change. Three transition types:
    - argument reveal
    - argument revision
    - function switch
  - Size of the effect:
    - On math, GPT 5.5 drops from 99.0% to 80.5% after six transitions.
    - On SWE-Bench Verified, agents burn their tool budget on search. Fewer than 4 of 100
      calls per turn are execution.
  - A function switch is the most damaging transition. Turn-wise intent tracking is
    near-perfect for reveals and revisions but weaker for switches.
  - Mitigations on BIRD-SQL with GPT 5.5:
    - A prompt recap that tells the model to revisit history helps.
    - An oracle recap that restates the full current intent each turn helps more, for
      example from 65% to 75% under a function switch.
    - All variants stay below the 80% single-turn level.
- Evidence: Controlled benchmark with simulated users.
- Relevance:
  - Directly tests the owner's "intent drifts through later prompts" claim, and supports it.
  - The best known fix is a correct restatement of the current intent, which is what a
    ledger would produce.
  - Quote: the authors call for systems that "actively recap what the user currently wants".

### 16. How Coding Agents Fail Their Users
- https://arxiv.org/abs/2605.29442 · Tang, Chen, Xu, Shi et al. (8 authors) · 2026-05-28 · research paper (full HTML read)
- Key points:
  - Data: 20,574 real coding-agent sessions from 1,639 repositories, mostly Claude-family
    agents.
  - Misalignment is measured as developer pushback, giving 16,118 validated episodes.
  - Symptom shares:

    | Symptom | Share | Notes |
    |---|---|---|
    | Constraint violation | 38.33% | 73.68% of these trace to failure to follow instructions |
    | Misread intent | 26.95% | 44.10% from an underspecified instruction filled with a plausible guess |
    | Inaccurate self-report | 22.58% | |
    | Faulty implementation | 17.82% | |
    | Wrong diagnosis | 11.56% | |
    | Overreach | 10.20% | |
    | Operational error | 2.87% | |

  - Impact and resolution:
    - 90.50% of episodes cost effort or trust rather than causing damage.
    - 91.49% of visible resolutions need an explicit user correction.
  - Misalignment carries over to adjacent sessions: 0.519 versus a 0.336 baseline.
  - Trends: the overall rate is falling, but constraint violations and self-report errors
    are growing as a share.
  - Example: a user asked whether pagination was possible, and the agent built infinite
    scroll and called it pagination.
- Evidence:
  - Real sessions, which is the strongest field data in this stream.
  - Silent workarounds are invisible in the logs.
- Relevance:
  - The largest class is a stated constraint being broken, not a constraint being lost.
  - A ledger records constraints, but it does not by itself make the agent obey them.
  - Misread intent comes second and supports asking or flagging.

### 17. MultiChallenge
- https://arxiv.org/abs/2501.17399 · Sirdeshmukh et al. (Scale AI) · 2025-01-29 · research paper (full HTML read)
- Key points:
  - Four categories: instruction retention, inference memory, versioned editing, and
    self-coherence.
  - Every frontier model scored under 50%. The best was Claude 3.5 Sonnet at 41.4%
    (automatic) and 38.3% (human).
  - An LLM judge with instance-level rubrics agreed with humans 93% of the time. A judge
    given the raw conversation agreed 36% of the time.
- Evidence: Benchmark with human-validated judging.
- Relevance: Checking intent against a distilled rubric is far more reliable than judging
  from the raw transcript. This bears directly on how to verify.

### 18. Ambig-SWE (interactive agents for underspecified tasks)
- https://arxiv.org/abs/2502.13069 · Vijayvargiya et al. · ICLR 2026 · research paper (full HTML read)
- Key points:
  - Uses an underspecified variant of SWE-bench Verified.
  - Letting the agent ask the user improves results by up to 74% over working without
    interaction.
  - Recovery of full-spec performance: Claude Sonnet 4 up to 89%, the Claude 3.5 models up
    to 80%, weaker open models much less.
  - By default, models do not ask and struggle to detect underspecification. One model
    never asked.
  - Sonnet 4 explored first and needed fewer questions (4.03 versus 6.02).
- Evidence: Controlled, with simulated users.
- Relevance:
  - Detecting a gap and asking pays off, but agents rarely do it unprompted.
  - Something outside the model has to trigger the ask.

### 19. Developer-LLM conversations (CodeChat)
- https://arxiv.org/abs/2509.10402 · Zhong, Zou, Adams · 2025-09-12 · research paper (full text fetched; abstract, method, findings and implications sections read)
- Key points:
  - Data: 587,568 real developer conversations from WildChat.
  - An intent shift is defined as a drop of more than 5% in the probability of the first
    topic.
  - Long conversations are driven by repeated changes of use case. In the topic with the
    longest conversations, three successive use-case changes were the most common 3-step
    pattern (16.0%).
  - The authors recommend that assistants detect intent shifts and confirm the redirected
    goal before continuing.
- Evidence: Large field data, but chat use rather than agentic coding.
- Relevance:
  - Intent shifts are common in real use and lengthen sessions.
  - Supports confirming a detected shift instead of silently following the latest prompt.

### 20. OnGoal (goal tracking in LLM conversations)
- https://arxiv.org/abs/2508.21061 · Coscia, Guo, Koh, Endert · 2025-08-28 · research paper (abstract only, plus the study-design section)
- Key points:
  - A chat interface that gives real-time, model-assisted feedback on how well each response
    aligns with the user's goals. It explains each evaluation with examples and shows goal
    progress over time.
  - In a between-subjects study with 20 participants on a writing task, participants spent
    less time and effort reaching their goals.
- Evidence: Small user study, on writing rather than coding.
- Relevance: The only source here where a goal tracker was tested with real users. The
  result is positive but weak and outside software.

### 21. Multi-IF
- https://arxiv.org/abs/2410.15553 · He et al. (Meta) · 2024 · research paper (abstract only)
- Key points: Uses 4,501 three-turn conversations in eight languages. Instruction-following
  accuracy falls each turn; o1-preview goes from 0.877 at turn 1 to 0.707 at turn 3.
- Evidence: Benchmark.
- Relevance: Instruction adherence decays turn by turn.

### 22. MT-Bench-101
- https://arxiv.org/abs/2402.14762 · Bai et al. · ACL 2024 · research paper (abstract only)
- Key points: Covers 4,208 turns over 13 tasks and 21 LLMs. Alignment and chat-specific
  training gave no clear multi-turn gains.
- Evidence: Benchmark.
- Relevance: Better models do not automatically fix multi-turn weakness.

### 23. Measuring and Controlling Instruction (In)Stability in LM Dialogs
- https://arxiv.org/abs/2402.10962 · Li et al. · COLM 2024 · research paper (abstract only)
- Key points:
  - Significant drift from the system instruction appears within eight rounds. The authors
    attribute it to attention decay.
  - Proposes split-softmax as a fix.
- Evidence: Small-scale, on older models.
- Relevance: A mechanism-level reason why intent stated early fades.

### 24. Drift No More? Context Equilibria in Multi-Turn LLM Interactions
- https://arxiv.org/abs/2510.07777 · Dongre et al. · 2025-10-09 · research paper (abstract only)
- Key points:
  - Measures drift turn by turn as divergence from a goal-consistent reference.
  - Finds bounded equilibria rather than runaway decay.
  - Simple reminders reliably reduce divergence (tested on tau-Bench).
- Evidence: Abstract only.
- Relevance: Counter-evidence. Drift may be bounded, and cheap reminders may be enough.

### 25. ClarifyGPT
- https://arxiv.org/abs/2310.10996 · Mu et al. · 2023 · research paper (abstract only)
- Key points:
  - Detects ambiguity by checking whether sampled code solutions agree, then asks targeted
    questions.
  - With real users, GPT-4 on MBPP-sanitized rises from 70.96% to 80.80%.
- Evidence: Abstract only.
- Relevance: Disagreement between candidate implementations is a cheap ambiguity detector.

### 26. HumanEvalComm
- https://arxiv.org/abs/2406.00215 · Wu and Fard · TOSEM 2025 · research paper (abstract only)
- Key points:
  - Modifies problem descriptions to make them inconsistent, ambiguous or incomplete.
  - Measures whether models ask, and whether their questions are good.
- Evidence: Abstract only.
- Relevance: Gives metrics for "did the agent ask when it should have".

## Part B - Platform and practice mechanisms

### 27. Claude Code hooks reference
- https://code.claude.com/docs/en/hooks.md · Anthropic · fetched 2026-11-27 · official docs
- Key points:
  - `UserPromptSubmit` fires on every prompt, including scheduled tasks, loop runs,
    background subagent reports and cross-session messages.
    - It receives the prompt and the transcript path. The default timeout is 30 seconds.
    - It can add context or block the prompt, but cannot rewrite it.
    - Added context is stored in the transcript and replayed on resume.
  - `PreCompact`: the hook's output becomes instructions for the compaction summary.
  - Prompt-type hooks run a single-turn model check. Agent-type hooks (experimental) run a
    verifier that has tools.
- Evidence: Official documentation.
- Relevance: Every prompt can be captured, classified and answered with a recap or a
  contradiction warning. No new platform feature is needed.

### 28. Claude Code /goal
- https://code.claude.com/docs/en/goal.md · Anthropic · fetched 2026-11-27 · official docs
- Key points:
  - One goal per session, up to 4,000 characters.
  - After each turn a separate model judges whether the condition holds. It uses only what
    appears in the conversation and does not run commands or read files.
  - The goal survives resume. A new goal replaces the old one.
- Evidence: Official documentation.
- Relevance:
  - /goal is a single, transcript-judged intent check.
  - It cannot hold a changing set of requirements or verify behaviour.
  - Per source 17, transcript-only judging is the weak form.

### 29. Effective harnesses for long-running agents
- https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents · Anthropic · 2025-11-26 · engineering blog
- Key points:
  - An initializer agent writes a progress file and a JSON feature list. Each of 200-plus
    end-to-end features starts with a false "passes" flag.
  - Later sessions may only flip the flag; editing or removing tests is forbidden. JSON was
    chosen because models overwrite it less readily than Markdown.
  - End-to-end browser testing caught premature "done" claims.
- Evidence: Practitioner report from the vendor, with no controlled numbers.
- Relevance:
  - A concrete pattern for tying acceptance examples to behaviour.
  - The feature list is fixed up front, though; it does not absorb mid-session intent
    changes.
  - Quote: it is "unacceptable to remove or edit tests".

### 30. Using PLANS.md for multi-hour problem solving (ExecPlans)
- https://cookbook.openai.com/articles/codex_exec_plans · OpenAI Cookbook · 2025-10-07 · vendor guide
- Key points:
  - A living plan with mandatory sections: Progress, Surprises and Discoveries, Decision
    Log, and Outcomes and Retrospective.
  - Any change of course must be logged with its reason.
  - Acceptance is written as observable behaviour.
  - The plan is self-contained enough to restart from. It is reported to sustain runs of
    more than seven hours.
  - It also tells the agent to resolve ambiguities on its own.
- Evidence: Vendor guidance and anecdote.
- Relevance: A decision log is a lightweight ledger. Its "resolve autonomously" stance
  conflicts with the ask-first evidence in sources 18 and 25.
  - Quote: "Resolve ambiguities autonomously".

---

## Could not fetch

These were found only as search snippets. None are counted, and none is used as evidence
above.
- arXiv 2604.00436, "Programming by Chat".
- arXiv 2604.20779, SWE-chat: corrections and rejections in real agent sessions.
- arXiv 2506.12347, how developers use AI agents.
- arXiv 2609.29744, "Between the Commits".
- arXiv 2507.20152, user goal state tracking.
- arXiv 2511.03508, multi-turn instruction following with dialogue state.
- IDSS (EMNLP Findings 2026), explicit situation state against intent drift.
- ATOD (AACL 2026), goal lifecycle states.

---

## Stream synthesis

### Findings

1. **Drift is real and large in controlled settings.**
   - Spreading one intent across turns costs about 39% on average (source 14).
   - Changing intent costs up to about 19 points on easy tasks and badly derails coding
     agents (source 15).
   - The loss is not missing information: one consolidated turn recovers about 95%.
   - The owner's premise holds for the model side.
2. **The worst drift is a change of goal, not a refinement.** A function switch hurts most
   and is tracked worst (source 15). Real developers switch use cases repeatedly, and this
   is what drives long conversations (source 19).
3. **In real coding sessions the top failure is a broken stated constraint**, at 38%, mostly
   from instruction-following failure (source 16).
   - Misread intent is second at 27%, and 44% of it comes from underspecified prompts.
   - Agents also misreport what they did (23%).
   - Users correct almost everything by hand (91%).
4. **Restating the current intent is the best-evidenced mitigation, and it is partial.**
   - User-turn recap closes only part of the gap (source 14).
   - An oracle recap of the full current intent helps most, but never reaches single-turn
     accuracy (source 15).
   - Simple reminders reduce divergence (source 24, abstract only).
5. **Verification needs a distilled rubric, not the transcript.**
   - An instance-level rubric judge agrees with humans 93% of the time, against 36% for a
     raw-conversation judge (source 17).
   - Claude Code's /goal judges from the transcript only (source 28).
6. **Asking helps, but agents rarely ask unprompted.**
   - Interaction recovers up to 89% of full-spec performance (source 18).
   - Agreement between candidate solutions flags ambiguity cheaply (source 25).
7. **What BMad offers for intent:**
   - A typed, append-only intent log in which a later entry supersedes an earlier one, and
     conflicts go to the user as fix or ignore (source 5).
   - Stable requirement ids with stale-link detection (sources 4 and 13).
   - A frozen intent contract per build, with an `intent_gap` halt that saves the attempted
     patch (sources 6 and 7).
   - An intent-alignment reviewer fed the verbatim intent (source 2).
   - Verification-gap and matrix-coverage checks (source 2).
   - Sofia's replan, which records a decision for each change (source 5).
7a. **New in v7 (unreleased preview):**
   - Sofia the PO replaces spec, ticket and correct-course, using the typed memory log and
     a lightweight replan.
   - `bmad-ingest` turns transcripts and threads into actionable notes.
   - `bmad-deep-recon` gives cited answers about the repo.
   - Install moves to the Skills CLI.
   - The intent auditor, verification-gap reviewer and Build loop all arrived in v6.11 and
     v6.12, not in v7.
7b. **What Claude Code provides:**
   - `UserPromptSubmit` sees every prompt and can add context or block, but cannot rewrite
     the prompt.
   - `PreCompact` output steers the compaction summary.
   - Prompt and agent hooks can run checks (source 27).
   - `/goal` holds one condition judged from the transcript only (source 28).
   - Per stream 01, compaction keeps the root CLAUDE.md, auto memory and the plan.
   - There is no built-in intent ledger, classifier or contradiction check. The hooks are
     the attachment points.
8. **What BMad leaves unchecked:**
   - It does not watch each chat prompt. Its log is fed at planning points from documents
     and transcripts, and Build reads only the most recent human messages.
   - No published evaluation exists for the log, the auditor or the replan. The HIPAA and
     A/B claims are self-reported.
   - The intent check in review is model judgement over intent plus diff. Only the matrix
     audit ties intent rows to executed tests.
   - Within the stream's scope, party mode, persona agents and the PRD/brief coaching paths
     are ceremony for an intent layer.

### Conflicts

- **Track within the session, or restart?**
  - The owner's position implies tracking intent inside long sessions.
  - Laban advises consolidating and starting fresh (source 14). BMad limits a session to one
    goal in a fresh chat and defers extra goals (source 3).
  - These approaches can be combined: the ledger could be the consolidated document a fresh
    session starts from.
- **Runaway or bounded?** Sources 14 and 15 show large drops that no recap fully closes.
  Source 24 finds bounded equilibria that reminders control. Source 24 was read at abstract
  level only.
- **Ask or decide?**
  - The OpenAI ExecPlans guide tells the agent to resolve ambiguity itself (source 30).
  - Sources 18 and 25 show asking pays off.
  - BMad sits between the two: it resolves from evidence first, then lists open questions on
    a finished design (source 3).
- **Better models, or the same problem?** Misalignment rates in real sessions are falling
  overall, but constraint violations and self-report errors are rising as a share
  (source 16). Source 22 finds alignment training does not fix multi-turn weakness.
- **Ledger, or obedience?** The largest real failure class is a known constraint being
  broken (source 16). Recording intent more carefully does not address that. Enforcement
  through tests, hooks or checks does.

### Open questions

- No source tests a per-prompt ledger on real coding sessions: prompts classified as
  requirement, change, clarification, preference or no-op, then merged into a living spec.
  BMad's log is the nearest design and has no evaluation. OnGoal is the nearest test, with
  20 users on a writing task.
- How accurately can a model classify the change a prompt makes? Source 15 shows tracking is
  good for reveals and revisions but weaker for function switches, which matter most.
- What does a ledger cost in latency, tokens and interruptions? Does flagging contradictions
  annoy users more than drift does? BMad's stance that human attention is the scarcest
  resource suggests the bar is high.
- Most controlled evidence uses simulated users. The real-session study (source 16) measures
  pushback, not silent drift that nobody noticed.
- Is a self-written recap good enough? The strong gains come from an oracle recap that is
  correct by construction.

### Implications for an intent layer in the factory core

Each implication is marked as evidenced (directly supported by a cited result) or inferred
(a design step beyond what the sources test).

1. **Keep a typed, append-only intent ledger, captured on every prompt.** (Inferred; the
   design is borrowed from BMad, source 5, and the mechanism from source 27.)
   - A `UserPromptSubmit` hook records each prompt and classifies its change as
     requirement, change, clarification, preference or no-op.
   - Entries get stable ids, and later entries supersede earlier ones.
   - A conflict goes to the user as fix or ignore and is never resolved silently.
   - Function switches and scope changes get an explicit confirmation, since sources 15 and
     19 show they are the costliest.
2. **Re-inject the current intent as a short recap.** (Evidenced as partial help: sources 14,
   15 and 24.)
   - Inject it each turn, or at least at `PreCompact` and on session start or resume.
   - Expect it to narrow drift, not remove it.
3. **Prefer consolidate-and-restart at goal boundaries.** (Evidenced: sources 3 and 14.)
   - When the ledger shows a goal switch, write the consolidated intent out and start a
     fresh session from it, rather than stretching one session.
   - This reconciles the owner's position with the contrary evidence.
4. **Verify against distilled acceptance examples tied to ledger ids, never the transcript
   alone.** (Evidenced for the rubric gap, source 17. The id link is inferred from sources 2,
   4 and 29.)
   - Each requirement or change entry carries an example that a Stop or agent hook actually
     runs.
   - /goal-style transcript judging cannot stand in for this (source 28).
5. **Enforce constraints, do not just record them.** (Evidenced as the top real failure:
   source 16.)
   - Constraint entries should compile to checks: tests, hooks or lint rules.
   - Completion claims should be verified, not trusted, since 23% of real failures are
     inaccurate self-reports.
6. **Freeze the approved intent per unit of work, and halt on intent gaps.** (Inferred from
   BMad, sources 6 and 7; asking is evidenced by sources 18 and 25.)
   - Split review findings into intent gaps and plan or code errors.
   - On an intent gap, stop, keep the attempted patch, and ask.
   - Detect ambiguity before building, for example when candidate solutions disagree.
