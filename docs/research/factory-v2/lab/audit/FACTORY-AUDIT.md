# Factory audit: every step against the lab's evidence (2026-12-13)

Scope: `plugins/factory` on branch `feat/factory-lab-losses` (HEAD a9eceea), and the two start-skill
variants on exp branches: B "ask-first" (77c0bbf) and B + consequence sweep (b0fbb22). Both variants
change only `skills/start/SKILL.md` and `skills/start/references/route.md` against the lab branch's
merge base de7bfe4 (`git diff --stat`). Everything else is shared.

Path abbreviations: `NB` = `docs/research/factory-v2/lab/NOTEBOOK.md`, `GOAL` = `docs/research/factory-v2/lab/GOAL.md`,
`X/` = `docs/research/factory-v2/lab/experiments/`, `F/` = `plugins/factory/`. Every verdict cites a measurement; a
row without one says "untested" or "never exercised". No experiment in the lab compares rebuild with
prune, so section 5 is judgement, labelled as such.

## 1. How to read the ledger

Outcome measured: **pass** (hidden-test pass rate), **verdict** (does the gate's status match the
oracle), **cost** (USD, turns, wall time), **ask** (questions that recover ask-only requirements).
Value kind: **beats** (better than baseline), **repairs** (undoes harm the factory itself caused),
**honesty** (truer status, no pass-rate change). Strength: n, p, and whether the run was one trial
per arm. HARD-51 runs are one trial per arm with a 21 to 26 percent same-arm flip rate (GOAL:11-13),
so any single HARD-51 count is weak.

"Never exercised" differs from "untested": 45 of 51 r1 trials took the fast lane and 6 never called
the CLI (NB:39); the loop engaged in 1 of 3 lab1-smoke trials (NB:303); no r1 trial sealed (NB:136,
NB:312). The full lane, high lane, intake, plan and reviewer mostly never ran on any bench.

## 2. Evidence ledger

### 2.1 Start skill (`F/skills/start/SKILL.md`, `references/route.md`)

| step | purpose | outcome / verdict | strength, cite |
|---|---|---|---|
| step 3, one `factory begin` call | open a run, pick a lane | cost; no pass effect: the 6 trials that skipped begin all resolved, so a mandatory begin was dropped | n=6, NB:39, NB:329-331 |
| step 5 (lab branch), principles stop when attended | record product values before work | ask: **hurt and helped**. Principles capture asked in 45 of 54 trials and spent one of two answer rounds, but deleting it without a replacement halved vague passes 16/36 to 8/36 | p=0.079, X/asking/RESULTS-H26c.md:10-12,25, X/factory-cost/RESULTS-H36.md:9-10,24,30, X/asking/ANALYSIS-H35.md:46 |
| step 5 variant A, "tight-skip" | skip asking on tight asks | pass: lower, 11/41 vs B 17/42 (no test of significance); dropped | NB:683-686 |
| step 5 variant B, open decisions first (77c0bbf) | ask product decisions in one message, no process questions | ask: **repairs**; 0 process rounds, best answer rate 34 of 36; pass: ties (B 20/24 vs 18/24 others) | p=0.724, X/asking/ANALYSIS-WHY-FACTORY-FAILS.md:47,59-73, X/asking/RESULTS-H39.md:20-25 |
| B + consequence sweep (b0fbb22) | grep records the ask changes, settle each consequence | pass: **repairs** B's loss of bake-cancel R07 (54% to 11/11 vs baseline 94%); lend-holds fell 9/12 to 7/12 by contract drift | p=0.006 for the B loss, n=11-12, X/asking/RESULTS-H38.md:11,23-25,34,44 |
| unattended: "ask nothing; a gap parks" (all three versions, e.g. h38b `route.md:31`) | never block on a person | pass: **hurt** (12/36 vs baseline 20/36) | X/asking/RESULTS-H26b.md:8-9 |
| unattended + assumptions list (H40) | flag guesses instead of asking | honesty: no effect, flag recall 59% = baseline; B + sweep 68%, within noise | X/asking/RESULTS-H40.md:19-22,27,32,55 |
| at most one question, route line, status, improve branch | bounded interaction, reporting | untested | `F/skills/start/SKILL.md:30-33,51` |

### 2.2 Loop skill (`F/skills/loop/SKILL.md` and references)

| step | purpose | outcome / verdict | strength, cite |
|---|---|---|---|
| fast lane: write accept example before code (SKILL.md:41-44) | spec-derived check written before code | pass: frozen spec-derived examples caused all 3 factory wins, but that flow was hard51 intake; prose never makes the agent write one (0 of 61, 0 of 6) | one trial, inferred counterfactual, X/loss-analysis/README.md:3,5,33-35,53, X/completion-audit/RESULTS.md:32 |
| `reject-` example rule (old) | prove the change refuses something | pass and cost: **hurt**, 30 of 54 trials stalled; repaired in examples.md (stalls 7/18 to 0/18) | X/asking/RESULTS.md:25,48, X/example-stalls/RESULTS.md:8-11 |
| freeze examples, never weaken (SKILL.md:60) | stop the agent bending the check to the code | pass: **hurt** when the example is wrong; it cannot be fixed (H26b, H28 hive-export) | X/asking/RESULTS-H28.md:29, NB:517 |
| change test in the project's style (SKILL.md:45-48) | a test that fails on base, passes on change | verdict: **helped**; discriminated in seconds where the whole suite gave nothing; "the extra tests are the useful part" | n=1 trial, NB:313-316, NB:73 |
| secrets check before commit, commit on branch | safety | untested (no incident measured) | `F/skills/loop/SKILL.md:48-49` |
| read verify JSON whole (SKILL.md:58) + `brief` key | stop re-runs caused by cut output | cost: **repairs**; cut reads 57 of 70 (r1) to 2 of 8, re-runs 0 | lab2-brief, one trial per task, NB:268-276, NB:406-408 |
| reviewer when tier advisory | second opinion | never exercised / untested | `F/skills/loop/SKILL.md:62-64` |
| attempt budget (`max_attempts = 3`) | bound retries | untested as a lever; it only mattered through `_escalate` | `F/defaults.toml:5`, NB:142-145 |
| ground.md, plan.md (tier-depth plans, architecture skill) | context and design before build | never exercised on benches (fast lane skips plan) | NB:39 |
| build.md: bug reproduce-first | prove a bug before fixing | pass: **hurt** when applied to non-bugs (39 of 40 false fails; qutebrowser broke a correct fix); now gated to `kind: bug` | NB:54,82,138, X/loss-analysis/README.md:30 |
| build.md: spike, unslop step | quality hygiene | untested | `F/skills/loop/references/build.md:42,67` |
| escalate.md (four park reasons, one question) | stop when a person must decide | untested as a prompt: the r1 false parks came from the kernel (`_escalate`, environment), not this file | `F/skills/loop/references/escalate.md:3`, NB:140-147 |
| report.md lessons, feedback.md, integrate.md | learning and PR flow | never exercised (no bench run had a remote) | `F/skills/loop/references/report.md:33-37`, NB:136,310 |

### 2.3 Other skills and agents

| part | purpose | verdict | cite |
|---|---|---|---|
| intake (accept + reject/NO_REJECT, freeze, park unattended) | full-lane ticket shape | the hard51 intake flow produced the 3 factory wins and 2 "checks tested the agent's reading" losses | X/loss-analysis/README.md:20,24-27,35 |
| intake unattended park (`F/skills/intake/SKILL.md:66-67`) | park instead of wait | same premise as H26b; hurt where measured | X/asking/RESULTS-H26b.md:8-9 |
| principles skill | record product values | only measured as the start-step detour (2.1) | X/factory-cost/RESULTS-H36.md:30 |
| improve, setup, stack, intake refs (bmad, questions, ticket-shape) | retro, install, stacked PRs | untested, never exercised | `F/skills/{improve,setup,stack,intake/references}` |
| `agents/reviewer.md` | advisory review | untested | `F/agents/reviewer.md` |
| `agents/verifier.md` | independent judge | not dispatched; `factory verify` runs the gate | `F/skills/loop/SKILL.md:58-64` |
| `references/principles.md` principle 3: "joins the default stack only when a measurement shows it helps" | governance | violated by most rows here | `F/references/principles.md:14` |

### 2.4 Kernel (`F/factory_cli/`)

| command / check | purpose | verdict | cite |
|---|---|---|---|
| `begin` writing `kind: bug` on every ask | lane and ticket | **hurt** (bug-repro false fails); fixed f9aa0f2, `kind: feature` | NB:54,76-89 |
| `freeze`, `verify-lock` (`verify_run.py:693-704`) | hash examples, fail on tampering | untested (no tampering observed) | - |
| `verify`: frozen examples on base and head | spec check | see loop row; unrunnable examples 22 of 76, fixed H7/H8 | X/loss-analysis/README.md:51 |
| `verify`: change-test base/head (`verify_run.py:434`) | discrimination from the diff's own tests | **helped** (verdict) | NB:313-316 |
| `verify`: `_bug_repro` (`verify_run.py:470`) | repro commit | **hurt** before f9aa0f2; now returns nothing unless `kind == bug` (`verify_run.py:475-479`) | NB:138 |
| `verify`: `_needs_discrimination` (`verify_run.py:625`) | pass only if something failed on base | verdict: no separation of right from wrong patches (2 of 4 vs 3 of 4); agent tests pass only 66% of right patches; on the base 27 of 33 fail to build, so the base side mostly measures compilation | X/fair-base-wrong-patches/RESULTS.md:25-28, X/judge-agreement/RESULTS.md:18,25 |
| `verify`: worktree base | the "before" side | **contradicted**: not a fair base in 4 of 4 classes, PYTHONPATH leak | X/base-env/RESULTS.md:8,12,19,35 |
| `verify`: whole configured suite, base-relative, per failing test (`_configured`:513, failing_units) | regression catch | verdict: **repairs**, 42 of 116 scenario verdicts moved toward the oracle, none away; cost: **hurt**, 47% of factory agent time (2,840 of the 3,255 s is one qutebrowser task), 12 minutes with no signal on flipt, ansible 40 of 46 minutes | NB:463-465, NB:416-417, NB:313-318, X/completion-audit/RESULTS.md:21 |
| `verify`: `_escalate` (raise tier on fail) | stop thrashing | **hurt** (12 of 18 false parks); removed 5061948 | NB:142-147,161 |
| `tier` + `_park_for_tier` (`verify_run.py:651`) | size/protected paths as risk | **hurt**, n=2: one r1 park by size alone (1,090 lines, passed regrade); untracked `__pycache__` counted (1,263 lines for a 52-line change). The other r1 parks were `_escalate` (12) and `environment` (5). Still live: `_UNCOUNTED` only skips `.factory/` (`tier.py:22,98-110`); no unattended bypass in `verify` (`verify_run.py:681-687`) | NB:142-146, X/asking/RESULTS-H28.md:30-31 |
| `regress` (other tickets' frozen examples) | T1 regression set | ratchet off in the lab; missed a regression | NB:192-196 |
| H20 feature-map regression oracle (not built in the factory) | which tests a change can break | verdict: catches 100% vs 3.7% (near-tautological), +26.8 points where informative, 0 false alarms, runs 0.51 of suite | X/trusted-throughput/h20/RESULTS.md:10-11,72,85,98 |
| hash-bound recipe re-prove (not built) | detect stale check commands | **falsified**, false flags 20% and 47% | X/adaptation/RESULTS.md:12,109 |
| `guard` (PreToolUse deny), `protect`, `[permissions]` defaults | block destructive and protected writes | untested (no incident measured) | `F/factory_cli/guard.py:218-250`, `F/defaults.toml:26` |
| `verify` lint check | style gate | untested | `F/factory_cli/verify_run.py:630` |
| `stop` hook | wait for background tasks | infrastructure; present 9 of 9 trials | NB:293 |
| `seal`, `next`, `run` claims/leases, `intent`, `config`, `module`, `setup`, `status`, `context-size` | lifecycle, backlog | seal: reached once (flipt, lab1-smoke), 0 of 51 in r1; the rest never exercised | NB:136,310-312 |

### 2.5 Whole-factory measurements

- Cost: 1.65x baseline mean per trial on HARD-51 (NB:67); 2.0 to 2.9x per pass on mini sets
  (X/example-stalls/RESULTS.md:8-11, X/asking/RESULTS.md:46, X/factory-cost/RESULTS-H36.md:25-26).
  Extra $0.086 per trial is 51% cache writes; about 7,500 characters of skill text, 11.7 turns vs
  8.3, correctness equal (X/factory-cost/RESULTS.md:19,27,31,37). About 5.4 calls per trial are
  bookkeeping (NB:66-73). GOAL's bar is 1.5x (GOAL:37-39).
- Pass rate: no bench shows the factory beating baseline. H39 ties (X/asking/RESULTS-H39.md:20-25,54),
  H40 ties (X/asking/RESULTS-H40.md:19-22), H29/H30 within noise (X/asking/RESULTS-H30.md:35),
  multi-session builds saturate with baseline 9 of 9 (NB:501), the published scaffold effect is
  0.29% of variance (NB:113).
- Contract drift: stated or discoverable requirements failed 0 times in baseline, pstack and Pocock
  over 216 trials and 18 times in factory variants (old 3, fixed 4, PR16 1, defer 5, seeded 5,
  A and B 0); "the factory's own spec replaced the repo's" (X/asking/ANALYSIS-WHY-FACTORY-FAILS.md:54-57).
  For the candidate, the live sign is the sweep's lend-holds drop by drift (X/asking/RESULTS-H38.md:34).
- Losses: factory hurt 2 of 13, neutral 10; ceremony crowded out solving in 0 of 13
  (X/loss-analysis/README.md:20).

## 3. Summary of the ledger

**Measured value, by kind.**
- Beats baseline: nothing at a significant level. The nearest is the frozen spec-derived example
  (3 wins, one trial, inferred, X/loss-analysis/README.md:3,35) and B's 20/24 vs 18/24 (p=0.724).
- Repairs the factory's own harm: B ask-first, the consequence sweep, the examples.md stall fix,
  `kind: feature`, `_escalate` removal, the verify `brief`.
- Honesty / verdict: base-relative per-test judging (42 verdicts toward the oracle), the change
  test, the feature-map oracle, the n=1 observation that the factory alone claimed nothing it
  could not check (X/trusted-throughput/SMOKE-RESULTS.md:50, NB:495).

The "beats" column is empty. That is the main finding: on every bench the lab has, the measured
value of the factory is the removal of its own failures plus a truer status.

**Measured harm, still live on the lab branch.**
- Size-tier park (`verify_run.py:681-687`) and the untracked-file count (`tier.py:98-110`); n=2.
- Whole-suite configured checks by default: 47% of agent time (NB:416).
- Frozen-example immutability with no repair path (X/asking/RESULTS-H28.md:29).
- Unattended "park, never ask" (`F/skills/intake/SKILL.md:66-67`; X/asking/RESULTS-H26b.md:8-9).
- Principles stop at start step 5 (lab branch), harmful as placed; B replaces it on exp branches.
- Contract drift: 1 case for PR16 (this branch), 0 for B, and the H38b lend-holds drop for the
  candidate (X/asking/ANALYSIS-WHY-FACTORY-FAILS.md:54, X/asking/RESULTS-H38.md:34).
- Cost 1.65x to 2.9x with no pass gain.

**Untested cost.** plan.md tiered plans and architecture step, reviewer, verifier agent, unslop,
spike, report lessons, improve, principles capture, stack, integrate, feedback, intake references,
guard, protect, regress, seal, next, claims and leases. Most of the ~7,500 characters of loaded
skill text (X/factory-cost/RESULTS.md:27) is in this group. Per principle 3 none should be default.

## 4. A factory built only from measured parts

1. **Start:** B + consequence sweep (b0fbb22), with its lend-holds drift open (X/asking/RESULTS-H38.md:34).
   One message of product questions. Unattended: an assumptions list instead of a park. That is
   unmeasured against parking (H40 compared arms, all with lists, and was falsified); it rests on
   the decision that stated assumptions are acceptable (NB:773).
2. **Build:** plain Claude Code editing; no plan, reviewer, lesson or principles step by default.
3. **Spec check:** a change test written in the project's style that fails on base and passes on
   head, run as a scoped command. Its measured value is cost (seconds against a 12-minute suite,
   n=1), not correctness: base/head discrimination does not separate right from wrong patches
   (X/fair-base-wrong-patches/RESULTS.md:25-28). So this factory has **no measured correctness gate**. Frozen spec-derived examples only when they can be written
   independently of the code (ideally by a separate agent from the locked spec) and with an
   explicit amend path, since a frozen wrong example is a measured loss.
4. **Regression check:** feature-map-selected tests (H20, 0.51 of suite), judged per test against
   a fair base, never the whole suite by default.
5. **Status:** pass / fail / inconclusive / assumed, honest when tests cannot run; no size park,
   no attempt-count park; a person is asked only for a real product decision.
6. **Kernel kept:** `verify_run` change-test and per-test base logic, `failing_units`,
   `verify_brief`, the stop hook. Guard and protect are kept as safety, labelled untested.

Expected effect from the evidence: pass rate equal to baseline (no bench has headroom), cost close
to baseline, zero self-inflicted failures (GOAL:44-45), and a truer status. It would not yet show
"better than baseline"; that needs a bench with headroom (section 6).

## 5. Rebuild or prune (judgement; no experiment compares them)

GOAL's criteria (GOAL:37-39) are non-inferiority within 5 points plus cost at most 1.5x. The
measured gap is cost and self-inflicted failures, not pass rate, so either path is judged on cost
and failure count.

**For rebuilding the skill layer from scratch on the measured core:**
- Most of the surface is untested or never exercised (sections 2-3), so pruning would be a long
  series of ablations, and single-fix arms are underpowered at this noise (NB:228-229).
- The harms come from premises (section 7), not individual lines; deleting lines leaves the
  premises in the remaining prompts (e.g. intake still parks unattended, `F/skills/intake/SKILL.md:66-67`).
- The cost is mostly loaded skill text and turns (X/factory-cost/RESULTS.md:19-31); a small new
  skill set removes it at once, and is itself one testable arm.

**For pruning:**
- The per-test base work cost 116 scenarios and many commits to get right (NB:343-473); it must not
  be redone. The kernel's verify and failing_units modules are the asset.
- No current bench can tell the two paths apart: single-ticket benches saturate (NB:499-504,
  X/asking/RESULTS-H39.md:54).

**Recommendation:** rebuild the prompt layer (start, loop, intake) as one small skill on the
measured core; keep and trim the kernel (drop the tier park and the default whole-suite run;
`_bug_repro` is already inert for features since begin writes `kind: feature`; keep change test, per-test base, brief). Test the rebuilt arm against the current
candidate on the cost and self-inflicted-failure endpoints, which a tight-spec bench can measure
today. Under the escalation rule (NB:776), three null iterations on a lever go to the director.

## 6. Where the factory's case has to be shown

Single-ticket work leaves no room: baseline gets every stated and discoverable requirement
(X/mini-headroom/RESULTS.md:27-30), saturates multi-session builds (NB:501), and ties on vague asks
(X/asking/RESULTS-H39.md:54). The open places are ask-only requirements, consequence requirements,
regressions over a long backlog, and status honesty, where field data shows the agent's verdict is
often the only gate (CI did not run on 89.5% of PRs, X/pr-mining/RESULTS.md:22). Building a bench
with measured baseline headroom there comes before either rebuild or prune can show value.

## 7. Design assumptions the evidence contradicts

| assumption in the design | evidence against | cite |
|---|---|---|
| Prose makes the agent write examples first | 0 of 61, 0 of 6 | X/completion-audit/RESULTS.md:32 |
| A check that fails on base and passes on head means correct | does not separate right from wrong (broad 2 of 4 vs 3 of 4); agent tests pass 66% of right patches | X/fair-base-wrong-patches/RESULTS.md:16,25-28, X/judge-agreement/RESULTS.md:18 |
| The worktree base is the true "before" | 4 of 4 classes differ, PYTHONPATH leak | X/base-env/RESULTS.md:8,26,35 |
| Running the whole suite gives signal | 12 minutes, inconclusive; 47% of time | NB:313-318,416 |
| Diff size signals risk | n=2: a 1,090-line park on correct code; untracked caches inflate size | NB:146, X/asking/RESULTS-H28.md:30-31 |
| Unattended means never ask; a park is a safe end | 12/36 vs 20/36; parks are wrong status on right code | X/asking/RESULTS-H26b.md:8-9, NB:140-146 |
| Principles before the work add value | spent answer rounds; only helped as an accidental clarifying round | X/asking/RESULTS-H26c.md:12, X/factory-cost/RESULTS-H36.md:30 |
| Frozen means trusted | a wrong frozen example cannot be fixed | X/asking/RESULTS-H28.md:29 |
| The factory's spec is the contract | it overrode the repo's stated API 18 times, others 0 | X/asking/ANALYSIS-WHY-FACTORY-FAILS.md:54-57 |
| Process adds correctness on a single ticket | ties on every bench; scaffold explains 0.29% of variance | X/asking/RESULTS-H39.md:20-25, NB:113 |
| Re-proving a recipe when its files change is cheap and precise | false flags 20% and 47% | X/adaptation/RESULTS.md:12 |
| Principle 3 governs the default stack | most default parts were never measured | section 3 |
