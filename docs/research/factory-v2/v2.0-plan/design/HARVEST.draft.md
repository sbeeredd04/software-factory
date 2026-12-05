# Harvest: lessons, intent and the environment, mapped onto the v2.0 plan (draft, 2026-12-04)

Status: a draft record, not a decision. It changes no other file in this plan. Corrections to D6, D9, CONVERGED and the principles map are listed in §6 as proposals awaiting owner rulings. No skill, rule or hook loads this file.

## What this is

The owner asked that the theory hold in this repository and that everything collected over time be gathered in one place. That covers:

- the lessons from past sessions;
- pstack and the no-comments rule;
- the reasoning behind Pocock's grill-me interview;
- the factory design and the retro;
- setting up an environment in which the agent's results can be verified;
- goals and intent captured properly, with thinking ahead about scope.

Three inputs fed it:

1. Three passes over the owner's private lesson notes: 137 lessons, each mapped to the FP principles, the paper's assumptions and theorems, and this plan. The notes are private. Lessons appear here only in general form and grouped by failure family, with no source names.
2. A pass over how intent is captured today, from request to ledger, with proposals.
3. A pass over how a verification environment is set up on a codebase that is already red.

The ids are new series, to avoid clashing with the paper's P1-P5, the paper's T1 and the rulings OR-n:

| Prefix | Series |
|---|---|
| LF | lesson families (§2) |
| BC | plan text in conflict with the baseline lesson (§3.2) |
| CTL | the control design (§3) |
| IP | intent proposals (§4) |
| SF | the sf-help amendment (§5) |

## 1. Where each named topic lives, and whether it is enforced

| Topic | Where it lives | Enforced today on dev | Gap |
|---|---|---|---|
| No comments (pstack's no-comments skill and Comment Sicko) | research/pstack.md:108; research/implicit-slop.md:124-125; CONTEXT.md:79 (poteto's text-liability input); CONVERGED §3.9a | No. Nothing counts or reviews comments | Comment density as a ratchet (D7's implicit catalogue) and constraint comments converted to a test or lint. A reviewer with fresh eyes may advise; only the ratchet may block (FP5) |
| pstack | research/pstack.md; CONVERGED §3.10; PRINCIPLES-MAP §D | Partly. Red-first freeze and the regression set are on dev | The per-project profile pstack lacks is the factory's difference (research/implicit-slop.md:64) |
| Pocock's grill-me interview | research/pocock.md:54 (grill-me), :26 (grill-with-docs); CONVERGED §3.1 (setup elicitation); PRINCIPLES-MAP §E | No. `/factory:setup` has no interview on dev | IP-4 (restated reading), IP-9 (only questions the code cannot answer), IP-2 ("what must not change?") |
| Factory design | CONVERGED, D1-D15 | Kernel slice only: begin, freeze, verify, regress, run phases | Build order §8; `factory ci` (D4) is the verdict and is not built |
| Retro | OR-29 (CONVERGED:609); the plugin is on feat/factory-v2 only | No | Ship as an optional module after v2.0 (OR-29). Its role in the loop: recurring failures become tests or lints, not prose |
| Environment for verifiable results | FP11; D2; D4 rule 4; D6 Stage 4 and ticket 0 | No. `doctor` checks the install, not the project (§3.1) | §3: the control |
| Goals and intent | FP1, FP2; the intent ledger; D3 (separate drafter); D6 criteria | Partly. `factory intent` records entries; no criteria interview | §4: IP-1 to IP-9 |
| sf-help | Owner spec, 2026-12-04 | No | §5: SF-1, an amendment against D6 and D10 |

## 2. Lesson families

Each family groups lessons from the three passes. "Notes" counts the private notes that recorded the failure; passes may overlap, so read the counts as an ordering, not as exact totals. Status: **gap** means nothing in the plan, **partial** means part of the rule is in the plan.

| Id | Family: the rule in general form | Notes | Maps to | Plan today | Status | Proposed home |
|---|---|---|---|---|---|---|
| LF-1 | Trust the live system, not the repository or a command's intent. After a merge or deploy, read back the deployed commit and its effective config; run the real user path end to end at the last hop before "done"; every environment-scoped operation names its environment and reads it back; close a production defect only on production evidence | about 34 | FP0, FP11, A7 | Live behaviour is post-merge detection (D4.md:197); config and environment are outside T8 (paper/02-kernel.md:78) | gap | A `verify-deployed` step in the recipe of any repo that deploys: compare the deployed commit and config with the merge SHA; report-only until proven, then blocking |
| LF-2 | A baseline failure is a blind spot, not a known quantity. Use the project's real CI command as the control, drive it to zero failures, compare failure reasons rather than names, and run under a second configuration (control parity: same lockfile, same code path, no untracked environment) | at least 9, plus the owner's own ruling | FP11, A6, A7, T8 | G-6 adopts the by-name rule the lesson rejects (§3.2) | conflict | §3 |
| LF-3 | Pair every empty result with a positive control that proves the search could have found something. Give each meaning of a missing value its own explicit value. A metric is evidence only about what it measures; a claim is no broader than the search behind it; reachability is never inferred from naming | about 20 (one lesson alone is restated 11 more times inside the notes) | FP0, FP3, T13 | `no_tests` is never green (D2.md:41-46); nothing generalizes it | gap | The FP3 analogue for queries: a check that returns zero items carries a probe case that must return one. Every verdict reports what it searched |
| LF-4 | Once test selection replaces run-everything, keep an always-run set (source-scanning ratchets, output pins), and select by coverage edges, never by names or imports | about 19 (the most recurrent failure in the set) | FP7, T1, T8 | T8 selection after D3's trigger (CONVERGED:561) | partial | A condition on T8: an always-run set in config, and selection only from recorded coverage edges |
| LF-5 | A second fix round on the same area is a design checkpoint: find the root cause and the design delta before patching again. Falsify first: show the failing case before the fix | about 9 | FP3, FP9 | Adopted as a candidate, not enforced | partial | A per-area round counter in the ledger that parks the ticket at round 2 with a design question |
| LF-6 | Read structured CI results, preflight every check-run on the SHA before merge, and land stacked PRs bottom up | about 7 | FP5 | The lander is planned (D4) | partial | Inputs to `factory ci` |
| LF-7 | Check for live work before a merge, deploy or restart touches a shared machine or environment; never kill by pattern; cap workers | about 10 | FP6 | Guards cover factory paths only | gap | A guard deny for pattern kills and daemon restarts; a quiescence probe before restart |
| LF-8 | Secrets never reach output: no environment dumps, and error paths scrub values | about 4 | FP10 | Secret-named files only | partial | A guard deny on environment dumps; a scrub test on the kernel's error paths |
| LF-9 | Do not encode judgment as a regex or keyword table; every guard must name an observed failure | about 8 | FP8 (in tension) | Not addressed | open | Owner question Q3 (§6) |
| LF-10 | Data and environment operations: diff the live schema and out-of-band config before promotion; dry-run destructive counts; probe effective privileges as the restricted role; check expiry on time-limited settings | about 7 | FP0, A7 | Outside v2.0 | gap | Not v2.0; recorded for the recipe catalogue |

Lessons that the plan already covers fully are not repeated here.

## 3. The control: a verification environment that a red codebase cannot fool

### 3.1 What dev does today

All paths are under `plugins/factory/factory_cli/` on dev.

- `_configured` (verify_run.py:287-305) runs each configured test and lint command once, on the change only, and maps any non-zero exit to fail. There is no base run, no per-test result and no failure reason: the whole suite is one bit.
- A suite that is already red therefore fails every ticket, and each failure raises the tier. The agent is pushed toward editing unrelated tests.
- Base comparison exists only for frozen examples and the bug repro. There, any non-zero exit on base counts as "fails on base", including a missing dependency in an unprovisioned worktree.
- Commands run through a shell and inherit the full environment, so a developer's git config or pytest options reach every check.
- `doctor` checks the installation. It runs no project command and reads no CI workflow.
- With no configured checks, verify passes on frozen examples alone.

### 3.2 Plan text in conflict with the baseline lesson

| Id | Plan text | Conflict | Proposed resolution |
|---|---|---|---|
| BC-1 | G-6, marked adopt: "A failing test is ignored only if it also fails on the base" (PRINCIPLES-MAP.draft.md:286); D9.md:305, "red-at-base is pre-existing" | This is the by-name comparison the lesson rejects: a regression inside an already-red test is absorbed | Revise G-6: a failing test is ignored only if it fails on base **for the same normalized reason, outside the changed area**. Inside the changed area it is a blind spot (inconclusive), never ignored |
| BC-2 | D6.md:178, Stage 4: "Never the full suite" | The control must be the real CI command, which is usually the full suite | Owner ruling. Option A: take the control from CI itself (its conclusion and per-test report for the base SHA). Option B: one full control run per base SHA in Stage 4, under its batch bound |
| BC-3 | C-2, "frozen cases fail on the base", as implemented | Any non-zero base exit counts as red, with no reason | Extend D2's failure signature to the project suite |
| BC-4 | D6.md:207: ticket 0 when no check proves or Doctor fails | A repo whose checks prove but whose CI is red does not get ticket 0 | Add a third trigger: the control is not green |

D9's "a red base means the line waits" and D6's "only ticket 0 while the repo cannot verify" already agree with the lesson.

### 3.3 The design

1. **Discover the control.** Read the CI workflow files with a line-based parser (the kernel is stdlib-only). The control is the whole ordered step list of the job triggered on pull requests, because setup steps are part of the environment. In this repo, CI installs pytest and sets a git identity before `scripts/check.sh`; tests that commit fail locally without that identity, and that is pollution, not red. Expressions, `uses:` actions, matrices, services and secrets are marked for a human, with the line cited. The human confirms the job once, at setup.
2. **Run it on base, in a clean worktree, under two configurations.** Configuration A: a provisioned worktree at the base SHA with an environment built from nothing, run twice. Configuration B: CI's own result for the same SHA when it exists, otherwise a container or a different home directory. Never inside an agent tool call.
3. **Classify each failure, by code.** Normalize the reason: paths, temp dirs, addresses, line numbers, durations, ports and PIDs become placeholders, but literals in the assertion message are kept ("assert 3 == 2" and "assert 4 == 2" are different reasons).

   | Observation | Class |
   |---|---|
   | Command not found, refused exit, Doctor failure | environment |
   | Fails in A, passes in B, or the reverse | pollution |
   | A1 and A2 disagree | flaky |
   | Fails everywhere with the same reason | red |
   | Fails everywhere with different reasons | unstable, treated as flaky |
   | Exit 0 with no tests executed, or a grown skip set | no_tests |

   The control is **green** when everything passes twice in A and B agrees; **red-known** when every failure is red with a stable reason and a fix ticket or signed quarantine; **unknown** otherwise.
4. **Gate by control state.**
   - **Unknown:** only ticket 0 and its children are accepted; the suite verdict is inconclusive, never pass.
   - **Red-known:** per test, base against head:
     - green to red is a regression (fail);
     - red to green is fixed;
     - red to red **with a different reason** fails;
     - red to red with the same reason inside the changed area is inconclusive;
     - red to red outside the area is listed as unverified;
     - present on base and missing on head fails.
   - **Green:** any red test on head fails.
5. **Ticket 0** stays open until the control is green, twice, in both configurations. It splits by code into one child per (reason, directory) cluster: environment items become recipe work, red items become fix tickets.

Models play no part in classification.

### 3.4 First slice (CTL-1)

`control.py` as pure functions, stdlib only, not wired into `verify` until BC-1 and BC-2 are ruled:

- `discover(workflows_dir)`;
- `parse_junit(xml, tree_root)`;
- `classify(runs_a, run_b)`;
- `judge(control, head, changed)`.

It ships with about 28 accept and reject examples written by a context that has not seen the implementation. The defining one is `reject-same-name-different-reason`: a by-name implementation passes it, so it can fail.

Settle before slice 2:

- the `gh` fields for a base SHA's run conclusion and artifacts [U];
- whether hosted runners allow network isolation [U];
- the cost of a full control run on a large repository, which needs BC-2.

## 4. Intent: nailing it, suggesting what fits, thinking ahead

These are discipline rules for every proposal:

- no asks during the build (FP2);
- no blocking model verdicts (FP5);
- new agent-facing text counts against the CONVERGED §3.9 caps;
- prefer frontmatter, packet fields and ledger events over prose.

External evidence for these proposals was read from abstract pages only and is not restated here [U].

| Id | Proposal | Mechanism | Serves | Measured by |
|---|---|---|---|---|
| IP-1 | Disagreement-based ambiguity detection | Three independent drafter calls each write only the expected output for a shared set of example inputs. The kernel compares them with no model; each input with unequal outputs becomes one multiple-choice question, recommending the majority. No disagreement means no question, and the consensus is recorded as an assumption | A6, FP2, FP4, FP8 | Escalation recall on underspecified tasks (E1); zero questions on fully specified controls |
| IP-2 | Scope fence: `unchanged:` and `out_of_scope:` frontmatter | `unchanged:` entries compile at freeze to old-equals-new cases, with the pre-change code as witness. `out_of_scope:` entries become ledger events that intake matches later re-requests against. The interview always asks "what must not change?", with a drafted recommendation | A4, A6, FP1, FP8 | PRs failing an `unchanged` case (caught overreach) |
| IP-3 | Assumptions survive the ticket | At seal, the kernel copies each recorded assumption into the intent ledger (decision, options, chosen, reversible, evidence). The digest lists open assumptions; the next criteria round asks them first as yes/no | FP1, paper T1 | The share of assumptions overturned |
| IP-4 | "I read this as" | The drafter writes at most three lines restating the request in the user's terms, inside the approved hash. Edits to the reading are recorded as capture corrections | FP1, A8 | Edit rate; zero edits across many epics is flagged as passivity |
| IP-5 | Thinking ahead as events | At criteria time, at most two foreseeable follow-ups per epic, each answered with one key: **now** (becomes a criterion), **later** (a deferred event, surfaced when a later request touches the same area), **never** (out of scope, IP-2) | FP1, A3 | The share of later requests that hit a deferred or ruled-out item |
| IP-6 | A vagueness signal code can check | A request is vague when the IP-1 candidates propose different epic splits or touched areas, when disagreements exceed a threshold, or when there is no candidate case. Attended: open the interview. Unattended: at most three must-ask questions with recommendations; the item stays not-ready | FP2, FP10 | Asks used on a vague request; fully specified requests route straight through |
| IP-7 | E1 measures the designed factory | State how the factory arm reaches the ask tool, and add never-ask and always-ask arms to test whether asking helps | T2, T4, T6 | Resolve rate per question across arms |
| IP-8 | Unrecorded-choice count | For each merged PR, list choice candidates from the diff (new public symbols, config keys, dependencies, edits outside the declared area, changed constants) and subtract those covered by a criterion, case or assumption. Measurement only | paper T3 | Threshold set after the first 50 merges |
| IP-9 | Only answerable questions | Code rejects a question that names a code fact (look it up instead, as Pocock's interview does) or that lacks a recommendation | FP2 | Questions per task; the share answered "your call" |

Priority if only three fit v2.0: **IP-7**, because without it E1 may not measure v2.0's channel; **IP-3**, which settles who writes assumptions and how long they live; **IP-1**, the only proposal that moves ambiguity detection out of pure agent judgment. IP-2 is the cheapest high-value check after those.

## 5. SF-1: sf-help as the entry point (amendment proposal against D6 and D10)

The owner's spec: sf-help asks the user, runs a read-only diagnosis of the codebase the agent is in, then either acts on a yes or suggests the next action, and it can start the factory.

- D10 deletes the `start` skill, so sf-help cannot be written as a layer above it. It replaces that entry point instead.
- **Diagnosis** is read-only and code-driven:
  - install health (`doctor`);
  - the control state (§3);
  - open runs and parks;
  - the regression set;
  - unratified assumptions (IP-3).
- **Action** needs the user's yes. The diagnosis decides what is offered:
  - ticket 0 when the control is not green;
  - the setup interview when no profile exists;
  - otherwise the next ready ticket.
- **Text.** It adds one skill and must fit the agent-facing text cap.

## 6. Corrections and owner questions

Staleness found while writing this:

- CONVERGED F5 ("no branch runs other tickets' cases") is false on dev: the regression set and `factory regress` landed in PR #8. FP7's enforcement column is out of date for the same reason.
- Build-order steps 2 and 4 are done (PR #5 and PR #6).
- `EXAMPLE_TIMEOUT = 60` (verify_run.py:27 on dev) and `regress`'s 60 s default are stale against OR-2's 300 s per case (CONVERGED:183).
- CI checks out with the default shallow depth (`.github/workflows/ci.yml`), so any CI check that compares with base must fetch the base first.

Questions for the owner:

| # | Question | Recommendation |
|---|---|---|
| Q1 | BC-1: revise G-6 to the same-reason, outside-the-area rule | Revise |
| Q2 | BC-2: where does the full control run? | Option A (CI's own result), with B as the fallback when CI publishes no per-test report |
| Q3 | LF-9 against FP8: when may a rule compile to a pattern match? | Only when the pattern names an observed failure and has a reject example; judgment stays advisory |
| Q4 | SF-1: adopt sf-help as the D10 entry point | Adopt |
| Q5 | Intent priority: IP-7, IP-3, IP-1 in v2.0 | Adopt |
