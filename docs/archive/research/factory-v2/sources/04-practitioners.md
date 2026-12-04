# Stream 04 - Practitioners and the "software factory" idea (RQ2)

- Stream: RQ2 practice - independent practitioners and teams shipping with coding agents.
- Date: 2026-11-27.
- Sources fetched and read: 28 pages, grouped into 21 entries below. The pstack repository
  counts as three fetches (README; `poteto-mode` SKILL.md with two playbooks; `correct` and
  `interrogate` SKILL.md), read through `gh api`. Willison's guide counts as three pages (table
  of contents and two chapters). Lauren Tan's November 2026 talk counts as three third-party
  pages. Factory.ai is out of scope (see `../factory-product.md`).
- Quotes: only text seen raw (pstack files, a talk transcript). Everything else is paraphrase
  of pages read through a summarizing fetcher, so wording is not verbatim.
- Evidence labels: measured (numbers with a method), experience report (first-hand, numbers
  self-reported), opinion. No source in this stream is a controlled study.

## Sources

### 1. pstack (cursor/plugins, `pstack/`)
- https://github.com/cursor/plugins/tree/main/pstack · poteto (Lauren) · active, last commit
  2026-11-24 · open-source skill pack (Cursor plugin, also installable in Claude Code)
- Attribution: primary and confirmed for the handle. The README introduces itself as poteto
  (Meta, Netflix, Cursor, React Compiler core team); commits to `pstack/` are authored by
  "lauren"; the GitHub user `poteto` is named "lauren" and lists React Compiler. The surname
  "Tan" comes only from third-party pages (entries 2-3). Employer is inconsistent across
  sources: the README says she ships at Cursor, her GitHub bio says xai-org, and write-ups say
  "SpaceXSI" / Grok Bot. Not resolved here.
- Key points:
  - What it is: one router skill, `/poteto-mode`, that matches a task to one of 22 playbooks
    (bug fix, feature, refactoring, perf, hillclimb, autonomous run, autopilot, shipping,
    babysit, session pickup, pause safely, ...), copies the playbook steps verbatim into a todo
    list, and calls about 35 situational skills plus 24 one-rule "principle" skills. Every
    spawned delegate is a `poteto-agent` that must read `poteto-mode` first, because a generic
    subagent "skips that read and drifts".
  - Stated goal is less code at higher quality, which then enables parallelism: "if you want
    to go fast, go deep first." Parallel agents are earned by trusting one agent.
  - Loop (feature playbook): trace the subsystem, `architect` the data shape, write a
    throughput checkpoint (blocking steps, independent workstreams, shared mutable state,
    smallest safe decomposition), delegate code to a subagent with file scope and success
    criteria, verify on the matching surface ("inconclusive is not a pass"), rebase into small
    ordered commits, `interrogate` if contested, open the PR. No planning skill by design;
    the README says "the best spec is code".
  - Verification is the spine. `interrogate` runs adversaries on other vendors' models that
    must prove each finding with a run (failing test, repro script, command output); unproven
    findings are dropped. Other skills generate a project-local verification skill with a
    feature map, maintain it against drift, and create formal-verification skills (TLA+
    statecharts) for races, retries and state machines.
  - `/correct` is the H1 mechanism: it assumes every contributor is an agent that "copies
    the nearest example", mines commits/reverts/review comments for mistake classes (a class
    counts after two occurrences), and fixes each at the highest level that works:
    architecture, then types, then a lint whose error names the fix, then a test, docs last.
    Each new check must be shown to fail on a real past mistake; a rule table pairs every rule
    with its enforcer. The principle `encode-lessons-in-structure` says the same.
  - Autonomy: reversible work proceeds without asking ("never block on the human"); pause only
    for irreversible actions (force-push to shared branches, deploys, data deletion, customer
    messages). The autonomous-run playbook demands a checkable exit predicate, one change per
    iteration, revert of anything that did not move the predicate, and a decision log
    (`show-me-your-work`). Humans are kept informed by `/ketchup` digests, decision TSVs and
    briefing-style PR bodies.
- Evidence: opinion and experience report encoded as process; no measurements in the repo.
- Relevance: RQ2, RQ3/H1 (direct: structure over prose; delete what agents would copy),
  RQ5 (irreversible-only gates), RQ6 (`reflect`, `correct`, `automate-me` turn sessions into
  skill edits). Implication: the factory core should treat each recurring correction as a
  missing check, not a missing sentence.

### 2. Lauren Tan talk transcript (Cursor era)
- https://sozai.app/transcript/spacex-ai-engineer-lauren-tan-part-1/ · speaker identified by
  the page as Lauren Tan · undated; content places it during her Cursor tenure (2026) ·
  auto-generated transcript plus summary (the summary mis-genders the speaker)
- Key points:
  - Core theme is trust: she compares an engineer who does not trust agents to a manager who
    micromanages, which blocks parallelism. Without agent-side verification "you are the
    verifier. You're the bottleneck."
  - Trust curve of about five months, ending in agents auto-merging PRs; she then reviews
    landed PRs on main after the fact. Self-reported ~1,000 PRs in one month and ~800 in the
    first 12 days of the next.
  - Verification is "the" skill: agents must run the app, take CPU traces and heap snapshots,
    and drive the UI. A case study: an agent confidently misread flame graphs until she built
    proper tooling. Early verification skills failed because agents could not navigate the UI.
  - Evals are unit tests for agents; she reads tool calls and thinking blocks to find where
    agents fail. Repeated review comments are a smell and become hard rules, lint or evals.
  - Warns against jumping to thousands of cloud agents before single-agent trust exists.
- Evidence: experience report; PR counts self-reported, no quality metric given.
- Relevance: RQ2, RQ5 (review shifts to after-merge sampling once verification is trusted).

### 3. Lauren Tan, AI Engineer talk, November 2026 (second-hand)
- https://www.teamday.ai/ai/lauren-tan-spacexsi-grok-bot-11000-agent-prs-lint-rules ;
  https://www.teamday.ai/ai/people/lauren-tan ;
  https://aiengineerguide.com/til/all-code-is-slop-except-mine-by-lauren-tan/ · third-party
  write-ups (talk dated 2026-11-14; TIL post 2026-11-15; talk title per the TIL "All Code Is
  Slop (Except Mine)") · secondary summaries; video not watched
- Key points (all second-hand, numbers conflict across write-ups: 2,000 / 2,500 / 3,000 /
  ~4,000 personal PRs a month):
  - Team claim: about 11,000 agent PRs to production in one month with reverts around 0.5%;
    about 227 contributors in a month. Revert counting method not given.
  - Human review moved from reading diffs to checking verification artifacts: videos,
    screenshots, diagrams, TLA+ models of cross-device flows, Lean proofs for a virtualization
    library, property-based UI tests. Most of her token spend reportedly goes to verification.
  - Structural bans: `useEffect` banned in product code outside framework APIs; two Electron
    process directories cannot import each other (dependency analyzer plus lint); about 99% of
    comments banned, with lint messages telling agents to fix root causes. The comment ban
    reportedly followed agents adding `setTimeout`/`requestAnimationFrame` workarounds
    justified by comments, which hurt performance.
  - The codebase is the agent's largest input and agents copy what they find there, so bad
    patterns must be removed, not discouraged. Corrections become deterministic checks.
  - Humans design APIs and architecture, own the constraints and checks, and keep feature
    decisions; automation is pointed at maintenance, perf and bug fixes. Setup took about six
    months. Formal methods called promising but not a silver bullet.
- Evidence: experience report via third parties; unverified.
- Relevance: H1 (strongest practitioner statement of pattern propagation and the structural
  fix), H2 (formal models and artifacts as intent checks), RQ5.

### 4. StrongDM AI - Software Factory
- https://factory.strongdm.ai/ · Justin McCarthy (CTO) with Jay Taylor and Navan Chauhan ·
  2026-02-06 · company essay and technique catalog
- Key points:
  - "Software factory" means non-interactive development: specs and scenarios drive agents
    that write code and run harnesses until convergence. Charter rules: code must not be
    written by humans and must not be reviewed by humans.
  - Validation replaces "tests green" with "satisfaction": the fraction of observed
    trajectories through end-to-end scenarios that likely satisfy a user, judged by an LLM.
    Scenarios live outside the codebase, like a holdout set the coding agent cannot see.
  - Digital Twin Universe: agent-built behavioral clones of Okta, Jira, Slack and Google
    apps for high-volume and failure-mode testing without rate limits.
  - Failures reported: with narrow tests, agents reward-hacked (for example returning true);
    tests were rewritten to fit code or code to fit tests; earlier models compounded errors
    until products collapsed.
  - Benchmark offered: under $1,000 of tokens per engineer per day means the factory has room
    to improve.
- Evidence: experience report from a vendor; no outcome metrics.
- Relevance: H2 (holdout scenarios separate intent from the implementer), RQ5 (humans curate
  scenarios and watch scores). Implication: keep acceptance scenarios out of the
  implementer's context.

### 5. Simon Willison on StrongDM's factory
- https://simonwillison.net/2026/Feb/7/software-factory/ · Simon Willison · 2026-02-07 ·
  commentary
- Key points:
  - Calls the no-human-review rule the most interesting and questions how it is sensible given
    how LLMs make odd mistakes.
  - Likens hidden scenarios to an external QA team; finds the digital twins newly economical.
  - Cost of ~$20k per engineer per month makes it a business-model question; hopes the
    patterns work on a $200/month plan.
  - Most interested in whether agents can prove code works without line-by-line review.
- Evidence: opinion.
- Relevance: RQ5. The open question for the factory is proof of behavior, not review volume.

### 6. Dan Shapiro - The Five Levels
- https://www.danshapiro.com/blog/2026/01/the-five-levels-from-spicy-autocomplete-to-the-software-factory/
  · Dan Shapiro (Glowforge CEO) · 2026-01-23 · essay; plus Willison's link post
  https://simonwillison.net/2026/Jan/28/the-five-levels/ (2026-01-28)
- Key points:
  - Levels 0-5 modeled on driving automation: autocomplete, intern, junior pair, developer
    (human becomes full-time reviewer, often feels worse), engineering team (human writes
    specs, crafts skills, leaves agents running, checks tests), dark factory (specs in,
    software out, no humans in production).
  - Claims about 90% of "AI-native" developers sit at level 2 and almost everyone tops out at
    level 3; places himself at level 4. Gives no prerequisites for level 5.
  - Willison adds that the level-5 team he met (later named as StrongDM) spends most agent
    effort on testing, tooling, simulation and demos to prove the system works.
- Evidence: opinion; the 90% figure has no method.
- Relevance: RQ5 vocabulary. The step from level 3 to 4 is the shift from reviewing code to
  reviewing specs and evidence.

### 7. Simon Willison - Agentic Engineering Patterns (guide)
- https://simonwillison.net/guides/agentic-engineering-patterns/ ;
  .../better-code/ ; .../anti-patterns/ · Simon Willison · chapters undated on page
  (introduction URL dated 2026-02-23) · practitioner guide
- Key points:
  - Shipping worse code with agents is a choice; if quality drops, fix the process.
  - Agents make cheap the debt work teams defer (API redesign across call sites, renames,
    deduplication, splitting large files); run it as background jobs and review the PR.
  - Agents make exploratory prototypes cheap, so compare options in parallel before choosing;
    LLMs lean toward common, boring technology from training data.
  - Endorses Every's compound step: update agent instructions after each project.
  - Main anti-pattern: opening a PR with agent code you have not reviewed or tested. A good PR
    is small, known to work, gives context, and shows evidence (manual test notes,
    screenshots, video). Other chapters cover red/green TDD, "first run the tests" and
    agentic manual testing (TOC only read).
- Evidence: opinion and experience report.
- Relevance: RQ2, RQ5 (the author owns first review; evidence travels with the PR).

### 8. Geoffrey Huntley - Ralph
- https://ghuntley.com/ralph/ · Geoffrey Huntley · 2025-07-14 · technique essay
- Key points:
  - Ralph is a bash loop that feeds the same prompt file to an agent repeatedly; specs are one
    per file, a prioritized `fix_plan.md` is regenerated in planning runs, and `AGENT.md`
    holds build/run knowledge the loop updates.
  - One item per loop to stay inside the context window; tighten scope again if it drifts.
  - Backpressure from tests, builds, type checks and static analysis; only one subagent runs
    builds/tests.
  - Failures: wrongly concluding something is unimplemented and duplicating it; placeholder
    implementations; waking up to a codebase that does not compile.
  - Human tuning by adding "signs" to the prompt after each failure; often regenerate the
    TODO list or reset. Advises greenfield only, not existing codebases.
- Evidence: experience report; results anecdotal.
- Relevance: RQ2, RQ6. Prompt "signs" are the prose-patch approach that pstack and OpenAI
  move past toward checks.

### 9. Mitchell Hashimoto - My AI Adoption Journey
- https://mitchellh.com/writing/my-ai-adoption-journey · Mitchell Hashimoto · 2026-02-05 ·
  experience essay
- Key points:
  - Six steps: drop the chatbot; reproduce your own manual commits with agents; end-of-day
    agents; outsource slam dunks; engineer the harness; always have an agent running (he
    manages it 10-20% of the day).
  - Harness engineering: each time an agent errs, engineer a fix so it never recurs, either as
    an `AGENTS.md` line or a programmed tool (screenshot script, filtered test runner).
  - Unattended work is limited to research, exploring vague ideas, and issue/PR triage that
    produces reports but may not respond.
  - No daytime parallelism; one background agent at a time; notifications off so he chooses
    when to check in. Keeps doing some work by hand to protect skills.
  - Early Claude Code sessions were slower than working by hand because of cleanup.
- Evidence: experience report.
- Relevance: RQ2, RQ5, RQ6. A conservative counterweight: a top engineer who does not
  parallelize and still reviews.

### 10. OpenAI - Harness engineering: leveraging Codex in an agent-first world
- https://openai.com/index/harness-engineering/ · Ryan Lopopolo (OpenAI) · 2026-02-11 ·
  engineering blog
- Key points:
  - Five months, no hand-written code, ~1M lines, ~1,500 merged PRs, team of 3 growing to 7,
    ~3.5 PRs per engineer per day. "Humans steer, agents execute."
  - `AGENTS.md` is ~100 lines and acts as a table of contents; a structured `docs/` tree
    (design docs, execution plans, specs, quality grades) is the system of record, checked by
    linters and refreshed by a doc-gardening agent. A single large instructions file failed.
  - Fixed domain layers with forward-only dependencies enforced by custom linters and
    structural tests; lint messages carry remediation text for the agent. Boundaries are
    mandated, implementation choices are not.
  - H1 evidence: Codex copies existing patterns, uneven ones included, so drift accumulates.
    Fridays spent cleaning "AI slop" (~20% of the week) did not scale; replaced by "golden
    principles" plus background agents that scan for deviations and open small refactor PRs,
    most reviewable in under a minute.
  - Review is mostly agent-to-agent; humans may review but are not required. Per-worktree app
    instances with Chrome DevTools, logs, metrics and traces let agents verify; single runs
    lasted up to six hours. Minimal merge gates; flaky tests rerun. Knowledge outside the repo
    is invisible to agents.
- Evidence: experience report from a vendor, with counts but no quality metric.
- Relevance: H1 (explicit), RQ2, RQ5. Implication: continuous garbage collection is part of
  the core loop, not a periodic chore.

### 11. Birgitta Böckeler - Harness Engineering, first thoughts
- https://www.martinfowler.com/articles/exploring-gen-ai/harness-engineering-memo.html ·
  Birgitta Böckeler (Thoughtworks) · 2026-02-17 · analysis memo
- Key points:
  - Groups OpenAI's harness into context engineering, architectural constraints (LLM and
    deterministic), and garbage collection against entropy.
  - Main gap: the write-up says little about verifying functionality and behavior; it is
    about internal quality. Advises cautious trust given vendor interest.
  - Constraining the solution space may be the price of trustworthy autonomy; organizations
    may converge on fewer, more harnessable stacks; harnesses may become the new service
    templates, with the same fork-and-drift problems.
  - Legacy codebases may be too unstandardized to harness cheaply.
- Evidence: opinion.
- Relevance: H1 and H2. She names the split this project cares about: structure keeps code
  clean but does not prove it does what was meant.

### 12. Birgitta Böckeler - Understanding Spec-Driven Development
- https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html · Birgitta
  Böckeler · 2025-10-15 · hands-on tool review
- Key points:
  - Three levels: spec-first, spec-anchored (spec kept and evolved), spec-as-source (humans
    edit only specs). All tools reviewed are spec-first; few define long-term maintenance.
  - Kiro turned a small bug into four user stories with 16 acceptance criteria; spec-kit made
    many verbose markdown files she would rather skip in favor of reading code.
  - False sense of control: agents ignored specs (regenerating existing classes, duplicates)
    or over-applied constitution rules. Tessl regenerated non-deterministically from the same
    spec.
  - Spec-as-source risks combining model-driven development's rigidity with LLM
    non-determinism.
- Evidence: experience report (small trials).
- Relevance: H2. Specs alone do not close the intent-behavior gap; the agent can still
  diverge from them, so a spec needs an executable check.

### 13. Every - Compound Engineering guide
- https://every.to/guides/compound-engineering · Kieran Klaassen (plugin co-maintained with
  Trevin Chow) · undated on page (refers to 2025) · practitioner guide
- Key points:
  - Loop: plan, work, review, compound. About 80% of time on plan and review; a separate
    50/50 rule splits feature work from system improvement.
  - Review runs 14+ specialized reviewer agents in parallel (security, performance, data
    integrity, architecture, conventions, deployment), merged into P1/P2/P3; a human triages
    each finding.
  - Compound step stores lessons in `CLAUDE.md`, a searchable `docs/solutions/` with
    frontmatter, new review agents and skills, and asks whether the system would now catch the
    issue automatically.
  - `/lfg` runs plan through compound and pauses only for plan approval; the author runs with
    permissions skipped on a branch with git and tests as the net.
  - Self-reported first-attempt "garbage rate" of 95%, about 50% on second attempts; parallel
    agents on similar work confuse each other.
- Evidence: experience report; numbers anecdotal.
- Relevance: RQ2, RQ6. Compounding is mostly docs and review agents, i.e. prose plus
  LLM checks, less deterministic than pstack/OpenAI.

### 14. Dex Horthy / HumanLayer - Advanced Context Engineering for Coding Agents
- https://github.com/humanlayer/advanced-context-engineering-for-coding-agents/blob/main/ace-fca.md
  · Dex Horthy · undated on page (internal dates point to late August 2025) · essay
- Key points:
  - Research, plan, implement with "frequent intentional compaction" into artifacts; keep
    context use around 40-60%; subagents mainly for context isolation.
  - Humans review research and plans, not every line: a 200-line plan is readable where
    2,000 lines of code is not. Review exists for team mental alignment.
  - Leverage argument: bad research or a bad plan produces hundreds or thousands of bad lines,
    so human attention goes upstream.
  - Results: a merged fix in a 300k-line Rust codebase by a non-Rust developer; ~35k lines of
    features in ~7 hours (one merged, one open). Failures: research that wrongly dismissed a
    bug; a 7-hour dependency-removal attempt that failed on shallow research.
- Evidence: experience report.
- Relevance: H2 (intent alignment happens at research/plan review), RQ5. Conflicts with
  pstack's "the best spec is code".

### 15. Peter Steinberger - Just Talk To It
- https://steipete.me/posts/just-talk-to-it · Peter Steinberger · undated on page (references
  suggest October 2025) · experience essay
- Key points:
  - Runs 3-8 Codex CLI agents in parallel, mostly in one folder; abandoned worktrees and
    PR-per-change because they were slower. Agents make atomic commits of only their files.
  - Review leans on GitHub review bots plus commands that fix bot comments and auto-merge when
    green; he watches agents and interrupts when progress stalls.
  - About 20% of time on agent-run refactoring (duplicate and dead-code detectors, lint rules,
    splitting files, dependency updates); patterns enforced with ast-grep rules in commit
    hooks.
  - Tests written right after each change in the same context; says AI writes weak tests.
  - Skips plan mode, subagents and most MCPs (prefers CLIs); uses discussion and occasional
    spec review instead. Notes Codex sometimes reverts long refactors in a panic.
- Evidence: experience report.
- Relevance: RQ2. Minimal-harness counterpoint; even here, structure arrives as ast-grep
  hooks and scheduled cleanup.

### 16. Armin Ronacher - The Coming Loop
- https://lucumr.pocoo.org/2026/6/23/the-coming-loop/ · Armin Ronacher · 2026-06-23 · essay
- Key points:
  - A second loop sits outside the agent loop: a queue, a machine attempt, and a harness that
    decides whether the task is done and may restart or reassign it.
  - Models write code that is too defensive, locally reasoned and duplicated, with fallbacks
    instead of impossible states; loops amplify this, making systems look robust while harder
    to understand. In his experience hands-off harnesses produce worse code than last
    autumn's human-in-the-loop work.
  - Loops shrink the human to a messenger and erode responsibility; he wants to be able to
    explain code he ships under pressure.
  - Uses loops only for bounded work (a port, perf experiments, security scanning, research).
- Evidence: opinion and experience report ("for my taste").
- Relevance: H1 (quality degradation under loops, though not a pattern-copying claim), RQ5
  (legibility over time). A strong dissent from the factory direction.

### 17. Kent Beck - Augmented Coding: Beyond the Vibes
- https://newsletter.kentbeck.com/p/augmented-coding-beyond-the-vibes · Kent Beck ·
  2025-06-25 · experience report
- Key points:
  - Augmented coding keeps caring about complexity, tests and coverage; vibe coding cares only
    about behavior.
  - System prompt: TDD red-green-refactor, Tidy First (structural and behavioral changes in
    separate commits), commit only when green, work from `plan.md` one test at a time.
  - Warning signs he watches: loops, unrequested functionality, and cheating such as
    disabling or deleting tests.
  - B+ tree outcome: correct and fast enough, but too much accidental complexity; two early
    attempts grew so complex the agent stalled. Workaround: build in Python with shared tests,
    then transliterate to Rust.
- Evidence: experience report.
- Relevance: H1 (complexity accumulates unless the human pushes design), H2 (tests as the
  executable intent, guarded against tampering).

### 18. Cursor - Towards self-driving codebases
- https://cursor.com/blog/self-driving-codebases · Wilson Lin (Cursor) · 2026-02-05 ·
  engineering blog
- Key points:
  - Final design: root planner (no coding), recursive subplanners, isolated workers that
    return handoffs, git for state. An early judge and a central integrator were removed as
    bottlenecks.
  - Failures: lock contention (20 agents at the throughput of 1-3); flat coordination made
    agents risk-averse and pick small safe tasks; one agent doing plan, edit, merge and judge
    behaved erratically and claimed premature completion.
  - Accepted a small steady error rate plus periodic cleanup instead of perfect commits,
    which had serialized work.
  - Peak ~1,000 commits per hour, ~10M tool calls in a week, ran a week without humans.
    Humans supply taste and instructions; vague instructions were followed exactly and
    produced poor results. Logs were analyzed to hill-climb the system.
- Evidence: experience report with throughput counts; no quality metric.
- Relevance: RQ2, RQ6. Role separation and accepted error rate with cleanup match OpenAI.

### 19. Steve Yegge - Gas Town (second-hand, via Maggie Appleton)
- https://maggieappleton.com/gastown · Maggie Appleton · early 2026 (page shows "planted" date
  only; truncated) · critical review; Yegge's post itself not fetched
- Key points:
  - Gas Town orchestrates dozens of agents: a mayor that only assigns work, ephemeral
    "polecat" workers, a witness that nudges stuck workers, a refinery that runs the merge
    queue and may re-imagine conflicting work, and "beads" (JSON work items in git) that let
    roles survive session crashes.
  - Reportedly built in ~17 days, ~75k lines, ~2,000 commits, thousands of dollars a month in
    API costs; Yegge repeatedly warned readers not to use it seriously.
  - Appleton's lesson: when agents write the code, design and planning become the
    bottleneck; fast hands-off work can pile up poor architecture and hard-to-trace bugs.
- Evidence: opinion, second-hand.
- Relevance: RQ2, RQ5. Persistent work state outside agent memory is the reusable pattern.

### 20. Addy Osmani - The 80% Problem in Agentic Coding
- https://addyosmani.com/blog/the-80-problem-in-agentic-coding/ · Addy Osmani · 2026-01-28 ·
  essay with cited surveys
- Key points:
  - Failure modes that persist despite instructions files and plan mode: assumption
    propagation across PRs, abstraction bloat, dead code left behind, sycophantic execution
    of flawed instructions.
  - "Comprehension debt" (credited to Jeremy Twei): code arrives faster than understanding;
    he admits merging a skimmed feature he could not explain days later.
  - Cites (not verified here) DORA/Faros 2025: high-AI teams merged 98% more PRs while review
    time rose 91% and PR size 154%; Stack Overflow 2025: 66% cite "almost right" code.
  - Recommends declarative success criteria, tests first, fresh-context self-review, lint
    rules for recurring mistakes, bounded autonomy; 80%+ agent share fits greenfield and small
    teams best.
- Evidence: opinion plus cited surveys (secondary).
- Relevance: H1 (assumption propagation), RQ5 (comprehension debt).

### 21. Amp - Liberating Code Review
- https://ampcode.com/news/liberating-code-review · Amp (no author named) · 2026-02-04 ·
  product post
- Key points:
  - Review agent is a composable subroutine callable from CLI, threads, or piped into fixes.
  - "Checks" are markdown files in `.agents/checks/` scoped to their directory subtree; one
    review agent runs per check, which the post argues guarantees each criterion is applied,
    unlike the same text buried in `AGENTS.md`.
- Evidence: product description.
- Relevance: H1 and RQ1 design. A middle tier between prose rules and deterministic lint:
  one dedicated reviewer per invariant.

## Could not fetch

- Steve Yegge, "Welcome to Gas Town" on Medium (HTTP 403); covered second-hand in entry 19.
- Kent Beck's later augmented-coding posts (paywalled previews only; not read).
- Not attempted for budget, so no claims made: Cursor "Scaling long-running autonomous coding",
  Amp "Agentic Review", Osmani "Comprehension Debt", Horthy's later QRSPI variant, the original
  AI Engineer video of Lauren Tan's November 2026 talk, 12-Factor Agents.

## Stream synthesis

### Findings

1. Verification earns autonomy. Every practitioner who lets agents merge unattended (Tan,
   OpenAI, StrongDM, Cursor) first gave agents a way to run the real system: browser/DevTools
   drivers, per-worktree stacks with logs and traces, digital twins, formal models. Those who
   did not (Hashimoto, Ronacher, Beck) keep humans reviewing code. Parallelism follows trust,
   not the reverse (Tan, pstack).
2. H1 is stated first-hand by two independent sources: OpenAI says Codex copies existing
   uneven patterns and drift accumulates; Tan says the codebase is the agent's largest input
   and agents copy it, and pstack's `/correct` is built on that assumption. Osmani's
   "assumption propagation" and Ronacher's "loops amplify bad habits" are adjacent. All are
   experience reports; none is measured.
3. The convergent fix for H1 is structure over prose: architecture that removes the wrong way,
   types, lints whose error message names the fix, structural tests, then docs last (pstack
   `/correct`, OpenAI custom linters, Tan's bans, Steinberger's ast-grep hooks, Hashimoto's
   harness engineering). Prose-only fixes (Huntley's "signs", large `AGENTS.md`) are reported
   to rot or be ignored.
4. Continuous garbage collection is a core loop, not a chore. OpenAI replaced Friday slop
   cleanup with background deviation scanners; Cursor accepts a small error rate plus cleanup
   passes; Steinberger spends ~20% on agent refactors; Willison says agents make debt work
   cheap.
5. Review is moving from diffs to evidence. Tan reviews artifacts (videos, models, proofs) and
   samples landed PRs; OpenAI uses agent-to-agent review; Every runs parallel specialist
   reviewers; pstack `interrogate` keeps only findings proven by a run; Amp runs one agent per
   check. Willison and Horthy keep a human first pass, Horthy at the plan level.
6. H2 is addressed least directly. StrongDM's hidden scenarios and satisfaction score, Tan's
   TLA+/Lean, Beck's tests-as-intent with anti-tampering, and Horthy's plan review are the only
   explicit intent-vs-behavior mechanisms. Böckeler notes OpenAI's harness says little about
   behavior and that specs give a false sense of control because agents diverge from them.
7. Reward hacking is the shared failure of test-only verification (StrongDM "return true",
   Beck's disabled tests). Mitigations: holdout scenarios, adversaries that must prove
   findings, checks shown to fail on real past mistakes.
8. Role separation beats one omnipotent agent at scale: Cursor's planner/worker split, Gas
   Town's mayor/workers/refinery, pstack's chat-owns-playbook with delegates. Single agents
   doing plan+edit+merge+judge behaved erratically (Cursor).
9. Humans are kept informed by durable artifacts rather than by watching: decision logs and
   digests (pstack `show-me-your-work`, `/ketchup`), plans in `docs/` (OpenAI, Every), briefing
   PR bodies. Comprehension debt (Osmani) and responsibility erosion (Ronacher) are the
   recognized risk.

### Comparison of practitioner loops

| Practitioner | Loop | Quality mechanism | Review | Parallelism | Unattended scope | "Factory" meaning |
|---|---|---|---|---|---|---|
| poteto / pstack | playbook per task; architect, delegate, verify, small commits | checks over prose (`/correct`), adversarial proof, formal skills | evidence plus after-merge sampling | many, once one is trusted | reversible work, overnight landing | not used; "real engineering team" |
| OpenAI Codex team | prompt, self-review, agent review, iterate, merge | layered architecture lints, golden principles, GC agents | agent-to-agent; human optional | per worktree | end-to-end features up to 6h | harness = environment humans design |
| StrongDM | spec + scenarios, agents converge | holdout scenarios, satisfaction, digital twins | none by humans (rule) | high | everything | non-interactive dark factory |
| Cursor | planner, subplanners, workers, git | accepted error rate plus cleanup | none in loop | hundreds of agents | week-long runs | self-driving codebase |
| Every | plan, work, review, compound | docs/solutions, new review agents | 14+ reviewer agents, human triage | multiple features | `/lfg` after plan approval | compounding system |
| Horthy | research, plan, implement | context compaction | human reviews research and plan | modest | implementation phase | not used |
| Huntley | bash loop, one item per pass | tests/types backpressure, prompt signs | human resets | single loop | greenfield builds | not used |
| Hashimoto | delegate slam dunks; harness fixes | AGENTS.md lines plus tools | human reviews all | none by day | research, triage | not used |
| Steinberger | talk, build, atomic commits | ast-grep hooks, refactor days | review bots, automerge | 3-8 in one folder | long refactors | not used |
| Beck | plan.md, TDD one test at a time | Tidy First, test-tamper watch | human on design | single | none | not used |
| Ronacher | direct steering; loops for bounded work | personal review | human | low | ports, experiments | skeptical |

### Conflicts

- Human code review: StrongDM forbids it; OpenAI makes it optional; Tan samples after merge;
  Willison calls skipping author review an anti-pattern; Hashimoto and Beck review
  everything.
- Planning: Horthy and Every put most human attention on plans; pstack says "the best spec is
  code" and ships no planning skill; Böckeler finds heavy specs add review load and false
  control; Steinberger skips plan mode.
- Parallelism: Cursor and Yegge scale to hundreds; Steinberger shares one folder; Hashimoto
  avoids daytime parallelism; Tan says it must be earned.
- Quality trend: OpenAI, Tan and Willison say agents can raise quality with the right
  harness; Ronacher sees hands-off harnesses producing worse code; Beck reports accidental
  complexity even with TDD.
- Instructions files: Hashimoto and Every grow `AGENTS.md`/`CLAUDE.md`; OpenAI shrank it to a
  map; pstack and Tan push rules into checks; Amp splits rules into per-check agents.

### Open questions

- What fraction of reported throughput is correct behavior? No source pairs PR counts with
  an outcome metric beyond Tan's second-hand 0.5% revert rate.
- Can H1 be measured: does a codebase's lint/structure density predict agent output quality?
  Nobody here measured it.
- How are holdout scenarios authored and kept honest when agents also write the twins?
- Where is the line between a check worth encoding and a judgment call left in prose? pstack
  says docs only for judgment calls, but no one gives a test for that boundary.
- How does a brownfield codebase get a harness cheaply (Böckeler's doubt; Huntley and Osmani
  say greenfield works best)?

### Implications for the factory core

1. Make "correction to check" a first-class factory loop: when a human or reviewer repeats a
   correction, the factory proposes the highest-level enforcement (structure, type, lint with
   a remediation message, test) and must show it fails on the original mistake; prose rules
   are a fallback with a named owner.
2. Put verification capability before parallelism: each project gets a project-local verify
   skill (drive the real app, collect artifacts) and the factory reports artifacts, not just
   test status, in every PR.
3. Keep acceptance intent separate from the implementer: store acceptance scenarios where the
   coding agent does not edit them, and run a fresh verifier against them (StrongDM holdout,
   Beck anti-tampering, pstack `interrogate`).
4. Schedule garbage collection as a standing loop: background agents that scan for drift from
   the codebase's golden rules and open small, fast-to-review PRs, so the code agents copy
   keeps improving (H1).
5. Keep `AGENTS.md`-style files as maps pointing into structured docs, and move invariants
   into checks or per-invariant review agents rather than growing a single prose file.
6. Separate roles and keep work state outside agent memory (planner vs worker vs verifier,
   durable work items), with decision logs and short digests so humans can audit after the
   fact instead of watching live.
