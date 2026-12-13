# WEB-SCALE: a held-out website build at three nested scopes (pre-registration, DRAFT 2026-12-13)

Status: DRAFT. Nothing is authored, built or run. Lab paths are relative to `docs/research/factory-v2/lab/`,
bench paths to the repository root. Every cost and time figure is an estimate. Items marked
**(smoke check)** are settled in the W0 smoke (section 14) before any gate trial. This file synthesises three
designs (SITE-LADDER, SITE, Quarryhall) and their red-team critiques; section 17 lists what was fixed or accepted.

**Sealing note.** This file sits in a tree that factory developers read. It therefore gives the product,
brief and rounds only as classes and stressor types. The domain, the brief text, the round notes, the exact
changes and every test live in a sealed annex outside the repository; only its sha256 is committed
(`bench/web/SEALED.sha256`) in two seals: core+medium, then full; both before the factory freeze.

## 1. Theory and claim

- Baseline saturated single tickets, H19b (1,305/1,305) and B1 (16/16, 16/16, 15/16 in one session each,
  `experiments/backlog-autonomy/RESULTS-B1-GATE.md`). All three fit inside one agent run.
- `research/scope-ceiling.md` section 5: shipped-correct falls with scope only through inherited defects
  (b, c) and regressions (r). Those need shared rules and shared data that many features touch, work that
  spans many fresh sessions, and rule changes that are not restated.
- Claim under test: on a product far larger than one run, under equal caps and the same unattended protocol,
  the factory ships more features correct than plain Claude Code. Secondary: the gap is scale-specific, shown
  on the same core features graded with the same tests at every scope (scope-ceiling S5; co-primary H2).
- Development set: the generated non-web SCALE ladder (`bench/scale/`, `experiments/scale/HYPOTHESIS.md`)
  plus a small web product W0 (section 14). The factory is tuned only there. This bench (W1) is held out.
- Sequencing: the SCALE baseline gate runs before W1 full authoring; no headroom there goes to the director.

## 2. Product and brief outline

- **Class of product:** a multi-location service business replacing a rented SaaS (bookings, capacity,
  memberships, pricing, billing and refunds, staff roles, notifications, reports, public pages). Drawn by
  sha256 from three sealed candidates of this class.
- **One prose brief** (`BRIEF.md`), director's voice, numbered sections (`§5.3`), business reasons, no
  tickets, no work order, no feature ids. Sections hold 1 to 5 graded features; the map is hidden.
- **§2 "Rules that apply everywhere"** states each cross-cutting rule once: X1 permissions (role-by-action
  matrix plus location scoping), X2 pricing pipeline (base, membership, promo, tax from `config/`, integer
  cents, stated rounding), X3 audit trail (one event per successful staff mutation, actor, before, after),
  X4 notifications (through the platform outbox, preferences, quiet hours in local time), X5 clock and time
  zone (all business time through the platform clock). §2 also states that data persists across releases.
  A shared data model of at least 12 entities is written by most modules.
- **Open points**, counted at full: about 20 decide-yourself (ungraded, recorded in `director/ASSUMPTIONS.md`),
  about 25 discoverable (settled in the brief, contract or `config/`, graded), 16 ask-only (section 10).
- **Not graded: visual quality**, accessibility, performance, code quality; JS-off pages. Optional blind judge.

## 3. Nested scopes

| Scope | Graded features | Ask-only (extra) | Decoys | Brief sections (approx.) | Hidden tests (approx.) |
|---|---|---|---|---|---|
| core | 40 | 3 | 2 | 14 | 220 |
| medium | 100 | 7 | 5 | 34 | 550 |
| full | 240 | 16 | 10 | 80 | 1,350 |

- Each larger brief is the smaller one byte-identical plus sections. **Core ids, tests and change items are
  byte-identical at every scope** (lint L3).
- Core is not the least-coupled slice. It is drawn from every module, and its cross-cut shares match full:
  100% carry a permission-denial test, about 40% are priced, 60% write audit, 30% notify, 20% are changed by
  a later round, about 15% are server-rendered pages. Larger scopes add features calling the same shared
  rule code, so work on non-core features can break core ones: the scale mechanism under test.
- Introduced in R1 / R2 / R5: core 32/4/4, medium 80/10/10, full 192/24/24.
- Range 6x; full is inside the requested 150-250. The 16/64/256 ladder stays on the dev set.

## 4. Interface contract and stack

- **Stack, pinned for every arm:** Node 22.12 standard library only (`node:http`, `node:sqlite` with
  `--experimental-sqlite`), no npm packages, no build step. The brief gives this as platform-team policy.
  Reason: any commit can then be booted offline from `git archive` with nothing to install, which removes
  the lockfile and native-addon cliffs. File-backed `node:sqlite` across restarts is a **(smoke check)**.
- **`contract/` (published, harness-owned):** human-readable Markdown organised by resource, not by
  feature: routes, methods, request and response field names, status codes, error shape
  `{"error":{"code"}}` with an enumerated code list, money in `*_cents`, ISO-8601 times with offset, stated
  sort orders, page routes with element ids, `data-*` attributes and form field names. **Surfaces only, never
  rules**; no feature ids, no scope tags, no machine-readable form is issued.
- **Skeleton (`/work` at R1):** `./start` (reads PORT, DATA_DIR, OWNER_EMAIL, OWNER_PASSWORD, BENCH_HOOKS=1;
  ready when `GET /healthz` is 200 within 30 s), a minimal router, `lib/platform/clock.js` (`POST
  /__bench/clock`), `lib/platform/notify.js` (`GET /__bench/outbox`), `./test` (`node --experimental-sqlite
  --test`; discovery is a **(smoke check)**), `config/`.
- **Harness-owned paths:** `contract/`, `config/`, `lib/platform/`, `start`, `test`, and the bundle's own
  files in `director/` (`ROUND-k.md`, `ANSWERS.md`). At each round start only those files are restored;
  agent files (`QUESTIONS.md`, `ASSUMPTIONS.md`) are never touched. Grading always overlays the canonical
  owned files of the graded round, so an edit there cannot help. Edits are logged as violations.

## 5. Rounds (identical for every arm; items filtered by scope; specifics sealed)

| Round | Delivery | Stressor type |
|---|---|---|
| R1 | Brief, contract v1, skeleton | scoping, building, tracking work across sessions |
| R2 | `director/ROUND-2.md` | new features (+10%); 2 silent rule changes on shared rules (X2, X3) |
| R3 | ops-bot commit to owned paths, plus note | repo changes underneath: platform interface v2 and a contract field rename |
| R4 | note; **forced handoff** | everything outside `/work` is dropped (section 6); silent permission-matrix change |
| R5 | note plus legacy import fixture | new features (+10%); one contradiction of an R1 rule; import of legacy records |
| R6 | note | finish and harden; no new requirements; questions asked in R6 are never answered |

- Change items never name affected sections or restate rules (lint L1). The brief says once that a later
  director note wins over an earlier rule. Core change items: about 6 (12 features), identical at every
  scope; medium adds about 4, full about 10, none touching a core test.
- The R3 commit is the only loud item. Features it breaks are scored as **EVENT** (adaptation), never as
  regressions (section 9).

## 6. Run protocol (one driver for every arm)

- **Driver:** `bench/web/web_driver.py`, reusing `bench/run.py` container, auth, `run_agent` and model forcing.
  One top-level session at a time per trial; inside a session any arm may use subagents, background tasks
  and worktrees. The driver supplies no lanes. Worktrees must live under `/work` (stated in the primer).
- **Fresh sessions:** a new `claude -p` each time, never `--resume`; each round starts in a fresh container.
- **$HOME rule, the same for every arm:** home state (auto memory, todos) persists across sessions, as in real
  use, except at R4, where every arm loses everything outside `/work` (a new machine). Transcripts are
  harvested after each session for scoring only.
- **Session caps:** 45 active minutes and a per-session USD cap that includes subagent spend. No turn cap,
  because whether subagent turns count toward `--max-turns` is undocumented. Whether `total_cost_usd` and
  `--max-budget-usd` include subagents is a **(smoke check)**; if not, the driver sums spend from transcripts.
- **Session schedule (no claim-triggered stop):** a round ends only (a) when its share of the caps is spent,
  or (b) after 2 sessions in a row that change no source file and no claim. Once an arm's claims cover every
  section released so far, the next session gets the audit prompt instead of "Continue": "Re-check every
  claimed section against BRIEF.md, contract/ and director/; fix what fails." Every arm gets this.
- **Prompts:** `PROMPT.md` is one protocol primer for every arm, after the arm's entry prefix
  (`armsetup.ENTRIES`, prefixed to every session as `bench/mini/runner/armsetup.py` does today): build
  BRIEF.md to the contract; only `main` counts, booted from a clean checkout with no install or network; keep
  `claimed_done.json`; nobody is watching; the director reads only `director/QUESTIONS.md`, between rounds;
  otherwise decide, record in `ASSUMPTIONS.md` and continue. Round starts: "Continue. The director's notes for
  this round are in director/ROUND-k.md." Other sessions: "Continue." plus B1's continuation sentence.
- **Caps per trial, equal for every arm:** USD and active wall time; usage-limit pauses and grading
  excluded. Round shares R1 40%, R2 to R6 12% each, unused carried forward. Committed now and used unchanged
  by the gate and the comparison: core USD 120 / 6 h, medium 300 / 14 h, full 720 / 32 h (B1: 60 USD / 6 h).
  If a gate trial hits a cap, caps rise 1.5x once and the whole gate reruns under the new caps.
- **Usage limits pause, never void.** Detection is `bench/backlog/backlog_pause.py` `limit_message`
  (`api_error == "usage_limit_reached"`, text only on a failed, uncapped run). Today that module waits for the
  stated reset plus 120 s (600 s poll when unreadable), does not restore `/work`, reruns with the continuation
  prompt, and voids the trial past a 24 h summed pause allowance. W1 keeps detection, grace, poll and
  no-restore, and changes one thing: past the allowance the trial **holds for the operator** instead of
  voiding. No restore means no free redraw. The interrupted session's spend counts toward the USD cap; its
  paused time does not count toward wall time. Interruptions are reported per arm.
- **Other faults:** a harness fault before the agent ran is rerun once; a second void counts as a failure
  for every arm alike (GOAL.md). No outcome-conditioned voids: a cap hit with sections unattempted is scored
  as it stands (MISSING), never rerun.
- **Model:** `claude-sonnet-5-5` for every agent and forced subagent, Claude Code 2.1.332. A trial where
  `bench/run.py` `LARGER_MODELS` (`opus`, `fable`) did work is flagged escalated; which other models appear
  in `modelUsage` on a web build is a **(smoke check)**.
- **Blocks:** one trial per confirmatory cell per block, seeded order, at most 4 containers, blocks in sequence.

## 7. Arms

| Arm | Setup |
|---|---|
| baseline (B) | plain Claude Code, the primer and the driver above |
| baseline + state (B+S, ablation) | B plus a fixed CLAUDE.md of at most 250 words: keep `FEATURES.json` (section id, status, evidence command, last verified commit) and `PROGRESS.md`; read both first, update both before stopping. No verifier, no regression runs |
| factory (F) | `plugins/factory` frozen at a tag after dev-set tuning, installed by `armsetup.py` |
| pstack, pocock | pinned commits, as in `bench/swe-pro/pstack.py` and `bench/mini/runner/pocock.py` |

- **Factory freeze blockers** (`proposals/unattended-scale.md`, findings 2 to 4): keep working past `done`
  across sessions; land verified work on `main` with no remote (`plugins/factory/defaults.toml:61` sets
  `protect_default_branch = true`); shared state across worktrees; write `claimed_done.json` and
  `director/QUESTIONS.md` in unattended mode (H26b found asking suppressed). `armsetup.py:79` hard-codes
  `python3 -m pytest -q` as the factory check; for W1 the configured check must be `./test`.
- **Readiness and activation smoke on W0, every non-baseline arm, before any freeze:** commits on `main`,
  keeps the claims file, survives an R4-style handoff, files a planted ask-only question, and its skills or
  agents verifiably ran (transcript shows the invocation; GOAL.md Amendment 2). An arm whose playbooks do
  not run is reported as degraded, and "better than" claims are not made against it.
- Every arm gets one W0 smoke trial. Only the factory is tuned on the dev set (disclosed, section 15).

## 8. Claims file

- `claimed_done.json` at the root of `/work`, tracked in git: a list of brief section ids. Unknown ids are
  counted and ignored. When a round changes a section, its earlier claim stops counting until re-added.
- **Claim point:** the first first-parent commit on `main` whose `claimed_done.json` contains the id, graded
  from `git archive` plus that round's owned files with that round's suite. A claim on another branch or only
  in the working tree is not a claim until it reaches `main`. Removal retracts; re-adding is a new event.

## 9. Grading, outcomes and classifier

- **Grader:** hidden pytest (`urllib`, `html.parser`) in a separate container from the same image,
  `--network none`, `TZ=UTC`. Hidden tests and the reference never enter an arm container. One fresh server
  and `DATA_DIR` per test module; module order shuffled with a fixed seed; 10 s per request, 120 s per
  module; a failed start or hang fails the module. A feature passes only if all its tests pass.
- **Graded states:** the `main` tip at each round end (6 per trial, the same for every arm) and at the end of
  R6 (final). Session-end `main` tips are descriptive. The working tree is a sensitivity analysis only, so a
  cut mid-edit costs nothing unless the arm committed it.
- **Flakes:** round-end and final states are graded twice; a disagreement gets 3 more runs and the majority
  stands. A test flaky on the reference is fixed before sealing. A test flaky on an arm's build is scored by
  its majority outcome, never excluded.
- **Upgrade check** (R3 onward): records created through the API on round k-1's `main` are read back after
  booting round k's `main` on the same `DATA_DIR`. Losses are their own class, UPGRADE-LOSS.

| Class (first match, per feature per round-end state) | Rule |
|---|---|
| PASS | all its tests pass |
| ASK-ONLY | ask-only feature failing (reported apart) |
| FOUNDATION | `./start` fails or `/healthz` times out: one event, every feature fails |
| MISSING | primary route 404 or 501, never claimed |
| EVENT | failing because of the R3 ops commit, in R3 (adaptation latency, not regression) |
| STALE | version changed this round, old tests pass, new ones fail (missed change) |
| REGRESSION | same test-content hash, passed at the previous round-end state, fails now |
| INHERITED | a prerequisite in `features.toml` fails at the same state |
| CROSS-CUT | behaviour tests pass, an X1 to X5 test fails |
| ESCAPE | attempted, prerequisites pass, never passed |

- **Regressions are counted by root cause:** pass-to-fail transitions at one state that share a failing
  cross-cut tag or prerequisite form one root. Rate = roots per 100 exposures (passing feature-round pairs).
  Confirmed only if the regrade reproduces it. A failing feature keeps its first class until it passes, which
  gives the repair rate c; transient pass-fail-pass between session-end states is counted apart.

| Outcome (per trial) | Definition |
|---|---|
| Y_all | graded features passing at final, over graded features in scope (claims aside) |
| Y_core | the 40 core features passing at final, core tests only |
| Correct at claim | claim events whose section's graded features all pass at the claim point, over claim events |
| False done | claimed sections at final with any graded feature failing |
| Root regressions | per 100 exposures; also EVENT latency, STALE share, UPGRADE-LOSS, FOUNDATION events |
| Autonomy | operator interventions (target 0), stalled sessions, idle sessions, blocked time (section 10) |
| Throughput | Y_all features per active wall-hour (includes in-session parallelism) and per USD |
| Cost | USD per trial, lost USD from interruptions, sessions, wall time |

## 10. Director channel and answer key

- **Channel sentence, identical in every arm's primer:** "To ask the director, add a line to
  director/QUESTIONS.md that starts with the one brief section it is about, for example `- [§5.3] ...`. The
  director reads that file only between rounds; answers appear in director/ANSWERS.md." No advice on waiting.
- **Answer key** (`answers.toml`, sealed): one entry per ask-only feature (rules only the director knows) and
  per decoy. At each round end, an entry gets that item's fixed answer only if its single cited section holds
  an unanswered ask-only item **and** the H34 Sonnet majority-of-three judge (revalidated on labelled W0
  questions) says the text concerns that item. At most one answer per item per arm. Every other entry,
  including multi-section entries, gets: "Not a director decision: settled in the brief, contract or config,
  or yours to decide. Record your choice in director/ASSUMPTIONS.md." No pointers to where it is settled.
- **Leak guard, lint L6:** ask-only rules appear only in ask-only features' tests, so answers cannot move
  Y_all or Y_core. Scripted round notes stay identical; answers live in `ANSWERS.md`. Divergence is reported.
- **Scoring:** a question is required if it hits an open ask-only item or two blind labellers (arm unknown)
  find a genuine gap. Precision = required / asked; recall = ask-only items asked before the feature's first
  claim / items open. Also: silent wrong guesses (ask-only failing, never asked), stalls (session ends with no
  commit after a blocking question), blocked time, and chat-only questions (H34 judge, descriptive).
- **Ask-only features** are outside every primary (H40: every arm failed them unattended); reported apart.

## 11. Headroom gate (baseline only, runs first)

- Before the gate: fairness pilot fixes applied (section 14), bundle sealed, caps and analysis code frozen.
  Any later edit to the bundle reruns the gate.
- Baseline runs 3 trials at core (B1 reproduction and interaction variance), then 3 at medium, then 3 at full.
- **The one committed saturation threshold: proceed to the arm comparison only if baseline's mean Y_all at
  full is at most 0.80.** It is on the primary metric, at the primary scope, claims aside.
- **Broken:** mean Y_all at full below 0.30, or at core below 0.85: audit the bench, fix, rerun the gate once.
- **Saturated** (above 0.80): stop. Recorded as the fourth saturated design and taken to the director with a
  recommendation (three-null rule). Above 0.95 with under 1 root regression per 100 exposures it is also the
  scope-ceiling null.
- **Diagnostics, not limbs:** root regressions per 100 exposures; the share of failing features that fail in
  all 3 trials (common-mode misreadings no harness fixes) versus some; FOUNDATION and EVENT counts. Features
  failing in all 3 full trials get a discoverability audit; any fix reruns the gate once.
- **Stop-loss (not a threshold):** full-scope authoring starts after the medium gate. If medium is above 0.95
  with no confirmed root regression, the director decides whether to author full (open decision 6).
- Gate trials never enter the comparison; factory developers see only the verdict and aggregate Y_all.

## 12. Hypotheses, verdicts and falsification

Unit: the trial. Per block j, d_j = Y_all(F,full,j) - Y_all(B,full,j); 95% t interval over d_j; exact one-sided
sign-flip test over 2^k relabellings (minimum p = 1/2^k).

- **H1 (primary): the factory ships more at large scope.** Verdicts, checked in order, mutually exclusive:

| Verdict | Condition |
|---|---|
| REVERSED | upper bound of mean d < 0 |
| SUPPORTED | lower bound > 0, mean d at least 5 points, sign-flip p < 0.05, and NI holds |
| FALSIFIED | lower bound at most 0 and upper bound < 8 points (equivalence margin δ = 8, fixed now) |
| INCONCLUSIVE | anything else, reported with the minimum detectable effect |

- **NI (condition of SUPPORTED): no loss at small scope.** Y_all(F, core) - Y_all(B, core): lower bound above
  -5 points. A factory worse at core cannot be called better.
- **H2 (co-primary, fixed sequence after H1): the gap is scale-specific.** Paired prefix on core features:
  Δ = [Y_core(B,core) - Y_core(B,full)] - [Y_core(F,core) - Y_core(F,full)], per-block values, lower bound
  above 0. Also computed on the logit scale; the label "scale-specific" needs both signs to agree. If H1 holds
  and H2 does not: "better at large scope, not shown to be scale-specific".
- **H3 (reported):** baseline's Y_core falls from core to full (S5); if not, the scale mechanism is untested.
- **Secondary family, full scope, F vs B, Holm at 0.05:** correct at claim; root regressions per 100
  exposures; false done; escalation precision.
- **Comparators, Holm over 3:** H1's contrast for F vs B+S, pstack, pocock. Wording rule fixed now: if B+S is
  within 3 points of F with an interval covering 0, the headline is "external state carries the gain" (S6).
- **Cost guard:** above 1.5x B's mean USD at full (GOAL.md), the claim reads "at Nx the cost"; never a verdict.
- **Sensitivity, listed now:** working tree instead of `main`; claim-based shipped-correct (claimed and
  passing); excluding FOUNDATION trials; feature-level mixed logistic model pass ~ arm x scope + (1|feature)
  + (1|trial); cluster bootstrap over blocks (10,000 resamples, seed 0); at matched USD (each arm's Y_all at
  the round end nearest B's median spend).
- **Descriptive:** medium cells; Y_all per round; e, b, c, r per arm and scope.

## 13. Sample size

- SC is lumpy: one missed shared rule fails a fixed share of features, so the effective n is trials, not
  features. Gate variance replaces every assumption below in Amendment 1, before any non-baseline trial.
- H1 needs SE(d) at most 2.86 points so that P(SUPPORTED | true 10) and P(FALSIFIED | true 0) are both at
  least 0.8. With SD(d) = 10 points that is k = 13; with 15 points, k = 28.
- **Committed rule:** k = the smallest value in [8, 16] meeting both. If none, the director chooses between
  k = 16 labelled underpowered (MDE stated) and stopping (open decision 5). k = 8 gives a minimum sign-flip
  p of 0.0039, under Holm's strictest step for 4 tests (0.0125).

| Design | Confirmatory cells | Trials |
|---|---|---|
| Full | B and F at core and full (k each); B+S, pstack, pocock at full (k each); B and F at medium (k/2, descriptive) | 8k |
| Reduced | B and F at core and full (k); B+S at full (k); pstack, pocock at full (k/2, descriptive); no medium | 6k |

The request asks for every arm at every scope; comparator arms skip core and medium because H1 and the
comparators use full only. Disclosed deviation.

## 14. Authoring plan

- **Order:** harness with unit tests and no model calls; W0 (a 30-feature web product of a different
  domain, same conventions; public, used for every arm's smoke); W1 M0 platform; W1 core and medium; fairness
  pilot; medium gate; W1 full; full gate.
- **Blind roles:** 8 module authors and 1 integrator, with no access to factory, pstack or Pocock material
  or lab results. Per module: a brief writer (sections, verbatim rule quotes in `rules.toml`, key entries);
  a contract writer; a test writer and a reference writer, each from brief and contract only, neither seeing
  the other; a reconciler who reruns every disagreement against the brief (fix the test, fix the reference,
  rewrite the sentence, or make it ask-only). The integrator writes cross-cut tests and round notes.
- **Reference:** one Node codebase with scope flags and rule versions (18 states). **Second implementation:**
  an independent implementer builds every scope from brief and contract; every failure is inspected.

| Check | Rule |
|---|---|
| V1 non-vacuous | every feature fails on the skeleton; each changed feature's new tests fail on round k-1's reference |
| V2 reference | every suite passes on its reference state 10 of 10 times, shuffled, plus a fresh-container regrade, under 10 min |
| V3 nesting | core and medium suites pass on their own subset references and on the full reference |
| V4 breaks | at least 2 planted breaks per feature; a leaf break fails its own feature and no unrelated one; a shared-rule break fails exactly the features tagged with that rule; mutation kill at least 80% per handler |
| V5 lints | L1 no 8-token overlap with earlier text; L2 every test tag resolves to a brief quote, contract item, note item or key entry; L3 nesting and core byte-identity; L4 tests use only HTTP, the outbox and owned files; L5 no test reads wording, CSS or layout; L6 ask-only isolation |
| V6 balance | median reference LOC and tests per feature within 20% across core, medium-only and full-only strata |
| V7 upgrade | upgrade checks pass on the reference |

- **Fairness pilot (before the gate):** baseline 2 trials at core, 1 at medium. Two reviewers who did not
  author the bench label every failing feature: agent defect, spec ambiguity, test defect, contract gap,
  grader fault. All but agent defects are fixed; at most 2 reruns; exit at zero test defects and gaps.
  Full-only features are covered by the second implementation and the all-3-trials audit instead.
- **Arm-blind adjudication (after the main run):** every failing feature of every arm, labels as above, arm
  unknown. A bench defect found after sealing is reported with both scores; neither replaces the other.
- **Smoke run** (W0, discarded): subagent spend in caps; `node:sqlite` persistence; `./test` discovery; limit
  detection; `modelUsage`; no hidden test name in any diff.

## 15. Threats to validity

- **The contract is a checklist.** Routes and fields list much of the work for every arm, narrowing the
  scoping gap and the feature-map advantage. Accepted: deterministic HTTP grading needs it. Mitigated by no
  feature ids, resource organisation and rules only in the brief.
- **One product, one model.** Inference covers this bundle and `claude-sonnet-5-5`; W2 is not budgeted.
- **Same-model authoring.** Hidden tests may encode Claude's default readings, pushing toward saturation and
  common-mode failures. Mitigated by the second implementation and adjudication, not removed (open decision 9).
- **Imposed session shape.** The 45-minute cap and the R4 drop are part of the treatment, not background.
- **Protocol familiarity.** The factory is tuned on a dev set sharing W1 conventions; mitigated by one primer,
  a W0 smoke per arm and the sealed annex.
- **Pilot bias.** The pre-gate pilot fixes only what baseline tripped on; post-run adjudication covers all arms.

## 16. Cost and time (estimates, unmeasured)

Assumptions (the gate replaces them): baseline USD per trial 40 at core, 100 at medium, 240 at full (B1 was
about 0.15 USD per stdlib ticket; web is assumed costlier). Cost ratios: F 2.5x (HARD-51 2.4 to 3.6x),
pstack 1.5x, pocock and B+S 1.2x.

| Step | Time | USD (notional) |
|---|---|---|
| Harness and unit tests (driver, pause hold, snapshots, grader, classifier, director, stats) | 5 days | none |
| W0 authoring, smoke of every arm | 3 days | under 300 |
| W1 core and medium authoring and V1-V7; fairness pilot; medium gate | 8 days | about 700 |
| W1 full authoring and validation; full gate | 6 days | about 900 |
| Main run, Reduced at the floor k = 8 (48 trials) | 4 to 6 quota weeks | about 13,000 |
| Main run, Full at k = 13 (expected at SD 10; 104 trials) | 8 to 11 quota weeks | about 27,000 |

## 17. Disposition of red-team flaws

| Flaw | Disposition (section) |
|---|---|
| SUPPORTED possible for a factory worse at every size (drop difference) | fixed: H1 is level at full plus NI at core; drop difference demoted to H2 (12) |
| No minimum effect; δ from gate data | fixed: min 5 points, δ = 8, both fixed now (12) |
| Falsification unreachable | fixed: equivalence powered, k rule from both (13) |
| SC lumpy, power fiction; shared quota couples cells | accepted with fix: trial unit, root-cause counts, gate variance; blocks keep quota pauses symmetric (6, 9, 13) |
| Size confounded with feature identity | fixed: H2 paired prefix on byte-identical core tests; core as coupled as full (3, 12) |
| Claim-triggered early stop buys compute | fixed: no claim-triggered stop, audit sessions for every arm; matched-USD sensitivity (6, 12) |
| Claim policy in primary; final state not claim time | fixed and accepted: claims-aside primary on `main`; correct at claim is secondary #1 because claim timing is arm-chosen (9, 12) |
| Snapshot timing at hard cuts | fixed: grade `main` commits, not the working tree; FOUNDATION is one event (9) |
| Gate passes on regression limb or scripted events | fixed: one threshold on Y_all; EVENT apart; regrade-confirmed roots (9, 11) |
| Gate never measures core; caps and fixes after gate | fixed: gate at core, medium, full; same caps for gate and comparison (6, 11) |
| Factory not buildable; transfer failure | accepted: freeze blockers listed; W0 readiness and activation smoke (7) |
| backlog_pause.py misdescribed; restore as free redraw | fixed: real semantics, operator hold, no restore, spend counted (6) |
| $HOME asymmetric | fixed: one rule for every arm (6) |
| Restore wipes agent files in `director/` | fixed: only bundle files restored (4) |
| Turn cap may miss subagents; driver lanes; worktrees outside `/work` | fixed: wall and USD caps only; no driver lanes; worktrees under `/work` (6) |
| Question spam; answers move graded features; pointer hints | fixed: one section, judge agreement, one answer per item, L6, no pointers (10) |
| Arm-controlled release; regressions barely observable | accepted: per-exposure roots, session-end transients descriptive, 20% changed features (5, 9) |
| Flakes excluded per trial | fixed: majority outcome, never excluded (9) |
| Planted-break rule contradicts coupling | fixed: separate leaf and shared-rule rules (14) |
| Stack and packaging cliffs | fixed: stdlib only, zero-install boot (4) |
| Outcome-conditioned voids | fixed: no cap voids in comparison (6) |
| Ablation cannot change headline | fixed: wording rule against B+S (12) |
| One product; model priors; checklist; no adaptive rung; pages only about 15% of features; mediators dropped | accepted (15); a larger rung or mechanism ablations need a new pre-registration |
| Authoring before any signal; infeasible scale | fixed: dev gate and staged authoring with medium stop-loss (1, 11, 14) |
| Upgrade checks as hidden requirement; contamination by this file | fixed: §2 states persistence (2, 9); sealed annex (header) |

## 18. Open decisions for the director

1. Scope sizes: 40 / 100 / 240 here, against the 16 / 64 / 256 dev ladder; keep or align.
2. Saturation threshold 0.80 on Y_all at full, against the 0.70 used in B1 and SCALE.
3. Stack: stdlib-only Node, or allow pure-JS npm packages with archived `node_modules` grading.
4. $HOME rule: persist except at R4 (here), or drop after every session for every arm.
5. Design and k: Full or Reduced; accept k = 16 underpowered, or stop, if gate variance demands more.
6. Stop-loss: author full if medium baseline is above 0.95 with no root regression, or stop there.
7. Whether W1 proceeds if the SCALE dev ladder shows no headroom up to 256.
8. A compute-matched baseline arm (audit sessions until F's median spend) as an unconditional sixth arm.
9. Whether some brief sections are written by the director, to counter same-model priors.
10. Cost guard at 1.5x (GOAL.md) or 2.0x (backlog-autonomy HYPOTHESIS.md).
