# Proposal: unattended runs at backlog scale (64 to 256 tickets)

Status: proposal, 2026-12-13. Nothing here is built. Audit of `plugins/factory` on
feat/factory-lab-losses plus three unmerged branches: exp/v3-kernel (fair base, scoped verify),
exp/v3-start (start skill) and exp/v3-featuremap (feature map, parallel query). Citations to those
branches carry the branch name. Paths are from the repository root.

## Question and premise

What must the factory have to take a backlog of 64 to 256 tickets and run it to the end with no
director present: many fresh sessions, parallel lanes, a verify per ticket before it merges, and a
question to the director only when one is required?

Premise from the lab: baseline Claude Code saturates every bench built so far. On B1, one session
of about 70 to 90 turns shipped 15 or 16 of 16 tickets with no regression
([RESULTS-B1-GATE](../experiments/backlog-autonomy/RESULTS-B1-GATE.md)). The one gap seen there
was at claim time: 7 of 48 claims were made on a commit that failed the ticket's hidden tests.
That count is exploratory and an upper bound, since a `Tk:` commit may be work in progress. If each
claim had merged as its own change, up to 7 would have merged broken. The factory's claim
can only be about work larger than one session, run without a director. This file lists what that
work needs. Each piece names a hypothesis that the SCALE bench below would test.

## Cross-cutting findings (these decide most of the gaps)

1. **Kernel state belongs to one checkout.** `Context.state` is `<project>/.factory`, and the
   project is the git top level of the working directory (`plugins/factory/factory_cli/common.py:46-70`).
   The order is `--project`, then `CLAUDE_PROJECT_DIR`, then the git top level, and each worktree is
   its own top level. Probe, no model, with neither of the first two set, run in a scratch repository
   and then removed: a run created and claimed in the main checkout did not show in a second worktree.
   There, `factory run list` printed `[]` and `factory next` printed null. `factory run create T1`
   then succeeded a second time. So claims (`claims.py`) do not stop two lanes from taking one
   ticket. Pointing `CLAUDE_PROJECT_DIR` at the main checkout would share state, but `Context.project`
   also drives git (`begin`'s branch switch, verify's diff), so the lane's work would happen there too.
2. **Nothing merges.** "You do not merge" (`plugins/factory/skills/loop/references/integrate.md:70`).
   With no remote, seal moves the run to `done` without merging (`plugins/factory/factory_cli/seal.py:62-66`),
   and `done` means a pull request is open (`.../loop/references/report.md:20-23`). Two things
   key off `done`: `after` ordering (`plugins/factory/factory_cli/next.py:47-53`) and the T1
   regression set (`plugins/factory/factory_cli/regress.py:22-36`). So dependents unblock, and old
   examples become regression cases, on code that never landed.
3. **The continue rule exists only in SPINE.** AD-16 says the loop calls `factory next` after
   `done` or `parked` (`docs/factory-v2/SPINE.md:329`). The loop skill says seal ends at `done`,
   "Report that and stop" (`plugins/factory/skills/loop/SKILL.md:65-66`). The report reference
   says not to run `factory next` (`report.md:5-7`). The exp/v3-start skill handles one ticket
   and ends (exp/v3-start `plugins/factory/skills/start/SKILL.md:51-59`).
4. **The driver exists only in the bench.** `bench/backlog/backlog_session.py` restarts fresh
   sessions with stopping rules and caps. The product has no equivalent. A session cannot start
   one, because `Bash(claude *)` is denied (`plugins/factory/defaults.toml`, `[permissions].deny`).
5. **The v3 branches do not combine yet.** exp/v3-kernel and exp/v3-featuremap both edit
   `verify_run.py` and SPINE. exp/v3-featuremap reruns a failing feature test on the base in a
   detached worktree, which is the copy exp/v3-kernel removed as unfair. A fresh lane worktree
   lacks ignored dependencies, the defect exp/v3-kernel `fair_base.py` names in its docstring.

## SCALE bench (assumed design)

No lab file names a SCALE bench. The closest design is the backlog ladder in
[scope-ceiling](../research/scope-ceiling.md) section 7: rungs of 16, 64 and 256 tickets that share
B1's first 16, with the arms baseline, state only, and harness, and predictions S1 to S6. SCALE below
is that ladder from the 64 rung up, with the additions an unattended factory needs.

- **Backlogs.** S64 first, then S256 if S64 shows room. Same family as B1: a brownfield Python
  seed with the stdlib and sqlite3, tickets in `tickets/`, hidden tests tagged by rule, lints L1
  and L2, and `features.toml` with `changed_in` and `interacts`
  ([HYPOTHESIS](../experiments/backlog-autonomy/HYPOTHESIS.md) section 2). Planted on top:
  `after` chains at least 4 deep, and 6 required decisions. These are 3 product calls that nothing
  in the repo settles and 3 changes to a protected path. Each has a scripted director answer that
  arrives one session after the question.
- **Forced handoff.** The per-session turn cap is set so that no session can finish: about 120
  turns, against B1's 70 to 90 for 16 tickets. Trial caps scale with the ticket count.
- **Arms, equal caps, one shared external driver.** The ladder's baseline + driver (B1's prompt and
  continuation) and state-only arms, then the factory with 1 lane, with 4 lanes, and with 4 lanes
  plus the independent verifier. Without a baseline + driver arm, the bench would measure the
  driver and not the factory.
- **Measures.** M1 tickets shipped correct at final. M2 regressions between checkpoints (per
  session and per merge). M3 broken at merge: the ticket's landing commit on the integration
  branch fails its hidden tests (B1's claim-time gap, generalised). M4 wall time and USD to the
  end. M5 escalation precision and recall against the planted decisions, plus silent wrong
  guesses. M6 handoff loss: tickets reopened, turns before the first edit, and sessions with no
  phase change. M7 lane collisions and merge conflicts.
- **Headroom gate first, baseline + driver only.** As in B1: proceed if baseline is at most 70% on
  M1, has at least 1 regression per trial, or has at least 10% on M3. If S64 saturates on all
  three, the only claim left is M4 throughput, and it is reported that way.
- **Thresholds.** The figures in the hypotheses below (2%, 2x, 80%, 30% and the rest) are
  placeholders. They are fixed at pre-registration from the gate's per-ticket variance, as
  HYPOTHESIS section 4 does for power.
- Bench note: B1's prompt requires commits on `main`, and the factory guards the default branch
  (`[guard].protect_default_branch`). Pre-registration must fix which branch gets graded.

## Pieces

Each table: what works, what is missing, the smallest build, the hypothesis, how SCALE measures
it, and whether SPINE changes (which needs director sign-off).

### 1. Driver loop: restart sessions and resume from state

| | |
|---|---|
| Works | Run records survive a session and are tracked (`SPINE.md:332`). `factory next` names the oldest open run (`next.py:56-88`). Leases expire, and the takeover is logged (`plugins/factory/factory_cli/runs.py:102-109`). The SessionStart hook prints a status line (`plugins/factory/hooks/hooks.json:14-23`). The Stop hook blocks only on background tasks (`plugins/factory/factory_cli/stop_hook.py:16-30`). |
| Missing | A process outside the session that starts the next one. A machine-readable stop test. The fix for finding 3. |
| Smallest build | `factory-drive` (stdlib Python, run by the director or the isolated runner, never by an agent). It loops: `factory status --json` (new fields: open, parked, merged, remaining). Stop when nothing remains, when only parked or parked-blocked tickets remain, on a cap, or after 2 sessions with no phase change (AD-16's no-progress rule). Otherwise start N sessions, one per lane, each with a fixed continuation prompt and its own session id. Reuse `backlog_session.py`'s stopping rules, so the baseline arm gets the same driver. Make the loop skill and report reference call `factory next` after `done`, as AD-16 says. |
| Hypothesis | HS1: with the driver, the factory finishes S64 in fewer sessions with no phase change and fewer reopened tickets than baseline + driver. Falsified if M6 is equal or worse. |
| SCALE | M6, plus the reason each trial stopped (all merged, parked, cap, no progress). |
| SPINE | Yes: a new AD for the driver, and AD-16's continue rule stated for sessions as well as turns. |

### 2. Picking the next ticket or tickets from the feature map

| | |
|---|---|
| Works | `after` ordering, a parked dependency blocks its dependents, and skip reasons are given (`next.py:1-11`, `:47-102`; `tickets.py:114-147`). exp/v3-featuremap adds `feature parallel`: pending features that share no file or data with work in progress, plus a deterministic conflict-free group (exp/v3-featuremap `feature_select.py:101-128`). |
| Missing | `next` offers only frozen tickets (`next.py:37-44`), but exp/v3-start begins with `--lane fast` and no freeze (its `SKILL.md:25`). A backlog imported without freezing is therefore invisible to `next`. Nothing imports a backlog into tickets, `after` edges and map entries. `next` returns one ticket and does not read the map. |
| Smallest build | `factory backlog import DIR` writes one `ticket.md` per file, with `after` and a pending feature entry whose `files` are a guess the agent marks as one. `next` accepts unfrozen tickets marked `ready`. `next --lanes N` returns up to N tickets that are mutually conflict-free under `feature parallel`, and whose `after` dependencies are merged (finding 2), not just `done`. |
| Hypothesis | HS2: map-guided picks give fewer lane collisions and merge conflicts than picks in ticket order, at equal lanes. Falsified if M7 does not drop. Caveat: the map's `files` are predictions, and how accurate they are is untested (exp/v3-featuremap `feature-map.md`, open question 2). |
| SCALE | M7 and lane idle time. Precision and recall of the predicted `files` against each reference diff. |
| SPINE | Yes: AD-16 pick order, plus AD-17 (still pending sign-off on exp/v3-featuremap). |

### 3. Parallel lanes in git worktrees

| | |
|---|---|
| Works | `begin` cuts `factory/<id>` from a base sha (`plugins/factory/factory_cli/begin.py:118-137`). Claims use an exclusive create plus a lease (`claims.py`). exp/v3-kernel's fair base runs one base window at a time per checkout (`base_revert_busy`). |
| Missing | Finding 1 (state per checkout). `begin` switches branches in the one checkout, so two sessions there collide. Nothing creates, prepares or removes lane worktrees. A new worktree lacks ignored dependencies. |
| Smallest build | (a) One state root: resolve `.factory/` for live state (runs, claims, features, intent) to the main worktree, through `git rev-parse --git-common-dir`. The lanes write only through the CLI, as now. (b) `factory lane open ID` runs `git worktree add <run.lane_root>/<id> -b factory/<id> <integration tip>` and then the project's setup recipe. `factory lane close ID` removes it. `run.max_lanes` caps the count. (c) A no-model test of the probe above that must refuse the second `run create`. |
| Hypothesis | HS3: at 4 lanes, wall time to the end of S64 drops by at least 2x against 1 lane, with no rise in M2 or M3. Falsified if the speedup is under 1.5x, or if correctness falls. |
| SCALE | M4, M2, M3 for the factory 1-lane arm against the factory 4-lane arm. |
| SPINE | Yes: AD-4 and AD-5 (where live state lives, and the fact that run records are committed per branch today, `integrate.md:15-32`), and AD-8 (claims across worktrees). |

### 4. Merge queue, with stacked branches when a dependency has not landed

| | |
|---|---|
| Works | `integrate.md` fetches, rebases, pushes and opens a pull request, and checks before any retry (`:6-70`). `factory:stack` restacks by merge, never rewrites a pushed branch, and merges bottom first (`plugins/factory/skills/stack/SKILL.md:26-33`, `:59-62`). |
| Missing | Finding 2. Any move of the base sends a clean rebase back through ground and a full re-verify, and a pushed branch is escalated (`integrate.md:34-45`). With N lanes merging, that is a storm of re-verifies and parks. No phase means "merged". |
| Smallest build | `factory queue add ID` and `factory queue run`: a serial local queue in the main checkout. Take one ticket. Merge its lane branch into the integration tip (`git merge --no-ff`). Keep the verdict when the ticket diff's `git patch-id` is unchanged and the tip moved no file in the ticket's affected set. Otherwise re-verify on the merged tree. Then run piece 6. On pass, advance the integration branch and move the run to a new `merged` phase that `after` and `regress` key off. A conflict sends the ticket back to build in its lane, not to the director. Remote mode is the same queue with `gh pr merge` once checks pass, into the integration branch only, never `main`. Stacking (starting a dependent on its dependency's lane branch) comes later, and only if lanes are seen idle waiting on `after`. |
| Hypothesis | HS4: per-ticket verify plus the queue keeps M3 below 2% where baseline + driver sits near B1's claim-time 15% (an exploratory upper bound). Falsified if the factory's M3 interval overlaps baseline's. |
| SCALE | M3 and M2 at every merge, plus re-verifies saved by the patch-id rule. |
| SPINE | Yes: AD-8 (a `merged` phase; integrate no longer ends at an open pull request), AD-11 (allow merges into the integration branch), AD-15 and AD-16 (`after` keys off merged). The director must sign off on agents merging. |

### 5. Per-ticket verify before merge

| | |
|---|---|
| Works | `factory verify`: the lock, fail-on-base, the T1 examples of other tickets (`plugins/factory/factory_cli/verify_run.py:616-622`, `:719`), configured checks, and an attempt budget (`runs.py:240-258`). exp/v3-kernel: a fair base in the real checkout, scoped pytest and go tests, and no size park. exp/v3-featuremap: tests of affected features as evidence (its `verify_run.py:723`). |
| Missing | The verdict is not bound to a patch. The planted-break proof is not in the kernel. Finding 5: the two branches must be combined, with exp/v3-featuremap's base rerun going through `fair_base`. |
| Smallest build | Merge exp/v3-kernel, rebase exp/v3-featuremap on it, and route its base rerun through `fair_base`. Record `patch_id` in the verdict event. Planted break goes in as advisory evidence only: mutate one changed line and record whether a change test fails. H41 held on one wrong patch. Among the 19 head-pass right patches the revert rule accepts, PLANTED rejected 2 more ([RESULTS](../experiments/planted-break/RESULTS.md)). As a gate at scale, false rejects become rework. |
| Hypothesis | HS5: at merge, the planted-break kill fraction separates the tickets SCALE grades broken from the rest better than the current rule does (H41 at n = 33, with n large enough to settle it). Falsified if separation is no better than the revert rule. |
| SCALE | M3, plus kill fraction against the hidden-test grade for every merged ticket. |
| SPINE | AD-9 for the fair base and scope (already drafted on exp/v3-kernel). Binding to a patch: yes. Planted break as advisory: no. As a gate: yes, later. |

### 6. Regression run of affected features after each merge

| | |
|---|---|
| Works | `factory regress` reruns every `done` ticket's examples (`regress.py:72-92`), but only inside verify on the lane's tree. exp/v3-featuremap `feature affected` selects tests by files plus shared data. That is the H20 oracle, whose 100% is by construction; the dependents-only variant reached 48% (`feature-map.md` on that branch). |
| Missing | No run on the integration tip after a merge. Nothing marks a feature `regressed`. No undo path. |
| Smallest build | A queue step after each merge: run `feature affected --base <tip before the merge>` plus `regress` on the merged tree. On a failure, `git revert -m 1` the merge commit (`reset --hard` is denied), mark the feature `regressed`, and send the ticket back to build with the evidence. Every 8 merges, run the whole suite once, since the scoped selection is a heuristic (exp/v3-kernel `verify_scope.py` docstring). |
| Hypothesis | HS6: post-merge selection catches at least 80% of the regressions the whole suite finds at those 8-merge points, at under half its cost. Falsified below 60%. |
| SCALE | M2, and caught-at-merge against caught-at-whole-suite against caught-only-by-hidden-tests. |
| SPINE | Yes: AD-17 (map status written from queue evidence), and AD-8 (a merged ticket reopened). |

### 7. Escalation channel

| | |
|---|---|
| Works | Four reasons to escalate, in one shape: a question, a recommendation and the evidence (`plugins/factory/skills/loop/references/escalate.md:3-21`). A park needs a question (`runs.py:146-155`). `next` skips parked runs and moves on (`next.py:72-75`). A parked dependency blocks its dependents (`SPINE.md:331`). Unattended mode (`plugins/factory/factory_cli/project.py:83-91`). exp/v3-start assumes product calls when unattended (its `SKILL.md:34-35`). |
| Missing | An inbox: status gives only a count (`project.py:100-104`). An answer path with no claim: `advance` checks the session (`runs.py:215-216`). Triage: `environment` and spent-budget parks (`runs.py:251-258`) are kernel matters, not director decisions. Assumptions live only in the final chat report (exp/v3-start `SKILL.md:59`), so the next session loses them. |
| Smallest build | Two park kinds. `required` covers new scope, a protected path, data loss, and a ticket that contradicts a merged feature in what users see. `deferred` covers environment and budget: retry once in a fresh session, then batch them for the director. `factory questions` lists required parks, each with its recommendation. `factory answer ID --answer` needs no claim and logs the director. `factory run note ID --assumption` writes a history event (`runs.log_event` exists, `runs.py:301-306`, but has no CLI). |
| Hypothesis | HS7: (a) escalation precision and recall are each at least 0.8 on the 6 planted decisions (the H21 draft, `OPERATOR-MODEL.md`). (b) While a question waits, the other lanes keep at least 70% of their no-park ticket rate. H40's evidence is against easy wins: flag recall was 59 to 65% in every arm ([RESULTS-H40](../experiments/asking/RESULTS-H40.md)). |
| SCALE | M5, tickets merged per hour while a park is open, and silent wrong guesses graded by hidden tests. |
| SPINE | Yes: AD-8 (park kinds; answering without a claim). |

### 8. Progress and handoff files a fresh session reads first

| | |
|---|---|
| Works | The SessionStart line (`project.py:94-112`): phase counts, the number of parked questions, and the intent version. INTENT.md is rendered from the log. Run records hold the history. |
| Missing | A fresh session gets counts, not the state of the work. It cannot see what merged, which lanes are in flight, the queue, the next picks, open questions or past assumptions. The loop skill tells it not to call `factory status` (`loop/SKILL.md:25-26`). |
| Smallest build | The kernel renders `.factory/PROGRESS.md` on every phase change, as it renders INTENT.md. It holds one row per ticket (phase, lane, last verdict, patch id), the queue, required questions, assumptions and the last 10 events, under a fixed byte budget. In unattended mode, SessionStart adds the next pick and the file's path. |
| Hypothesis | HS8: turns before the first edit in sessions 2 and later fall by at least 30% against baseline + driver (whose state is git and its own notes), and no merged ticket is reopened. Falsified if neither moves. |
| SCALE | M6. |
| SPINE | Yes: AD-5 (a new rendered file) and AD-12 (what SessionStart injects). |

### 9. A pstack-style independent verifier

| | |
|---|---|
| Works | `plugins/factory/agents/verifier.md` is read-only and judges a change it did not write, but only when a person asks. AD-9 says it is not the gate. The kernel gate is mechanical, but the tests it runs are the author's own. pstack's rules: the author never gives the verdict, a finding counts only when a rerun reproduces it, and a verdict covers one patch ([pstack-deep](../research/pstack-deep-2026-12.md), section 2). |
| Missing | A verifier that sees the ticket and the running product, not the author's tests or transcript, placed where it gates. |
| Smallest build | A queue step before merge, limited to tickets of tier medium or higher, or tickets that write data other features read. A fresh subagent gets the ticket text, the verification recipe and the merged tree, and writes probes, each with a command. The kernel reruns each command. A probe that fails on the merged tree and passes on the fair base, for a regression, or fails where the ticket says it must pass, sends the ticket back to build. A finding with no reproducing command is logged and does not block. |
| Hypothesis | HS9: the verifier arm halves M3 against the factory without it, at no more than 1.3x the cost. Falsified if M3 does not fall, or if reproduced findings are mostly disputes over wording in the ticket. |
| SCALE | M3 and USD, the factory 4-lane arm against the factory 4-lane arm plus verifier. |
| SPINE | Yes: AD-9 (the verifier gates inside the queue). |

## Build order (each step is measured before the next)

1. One state root and the probe test (piece 3a). Without it, nothing parallel is safe.
2. The fix for the continue rule, unfrozen `ready` tickets and `backlog import` (pieces 1 and 2).
3. The driver, written into the bench first so that both arms share it. Then the S64 headroom
   gate, baseline + driver only.
4. A serial local queue with a `merged` phase, patch-id binding and the post-merge regression
   (pieces 4 to 6). One lane first.
5. PROGRESS.md, assumption notes, `questions` and `answer` (pieces 7 and 8).
6. Lanes greater than 1 with `next --lanes` (pieces 2 and 3). Then the verifier (piece 9).
   Planted break stays advisory. Stacking is built only if lanes are seen idle on `after`.

Stop rule, as for every lever: 3 iterations with no measured gain, then the question goes to the
director.

## SPINE changes that need director sign-off

| AD | Change | Pieces |
|---|---|---|
| AD-4, AD-5 | Live state in one root shared by all worktrees. PROGRESS.md as a rendered file. | 3, 8 |
| AD-8 | A `merged` phase. Park kinds. An answer without a claim. Claims that hold across worktrees. | 3, 4, 6, 7 |
| AD-9 | Verdict bound to a patch id. The independent verifier as a gate in the queue. | 5, 9 |
| AD-11 | Agents may merge into the integration branch, never `main`. | 4 |
| AD-12 | SessionStart in unattended mode names the next pick and PROGRESS.md. | 8 |
| AD-16 | Continue across sessions. `next --lanes`. `after` keys off merged. Unfrozen ready tickets. | 1, 2, 4 |
| AD-17 | The feature map (pending on exp/v3-featuremap). Map status written from queue evidence. | 2, 6 |
| New AD | `factory-drive`: who runs it, its stop rules, and that agents never start it. | 1 |

## What this does not claim

No measurement shows any of these pieces helps. B1 says one session handles 16 tickets, so the
bench must force the handoff before the driver, lanes or progress file can be shown to matter.
H20's 100% catch rate and H41's single wrong patch are too thin to justify gates. Both stay
advisory until SCALE grades them.
