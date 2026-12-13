# Backlog autonomy: pre-registration (draft, 2026-12-13)

Status: draft. Nothing has been built or run. The headroom gate (section 3) runs first, with baseline only.
No other arm runs until the gate passes and this file is committed. Paths are relative to the repository root.

## 1. Theory: which measured baseline failures a backlog run should expose

The small builds are saturated. Over 9 trials of five-session builds of about 17 features, baseline was
perfect: 1,305 of 1,305 hidden tests, 0 regressions, 0 false claims
(`docs/research/factory-v2/lab/experiments/trusted-throughput/H19B-SATURATION.md:8-16`, `:32-36`). A backlog
bench is only worth building where baseline has been seen to fail. The sources are graded below.

Measured baseline failures (evidence):

| Mode | Evidence | Backlog lever |
|---|---|---|
| Wrong solution with a clean exit on a large real repo | HARD-51: baseline lost 8 of 46 valid trials (`bench/swe-pro/results/hard51/summary.md:5`). All 8 failing rows in `bench/swe-pro/results/hard51/trials.jsonl` end `result_subtype: success` (a clean exit, not a recorded done claim) with a 3 to 21 KB patch after 4 to 27 turns (count: reward 0 where arm is baseline). | Tickets in a repo larger than the toy specs; claims are recorded and scored |
| Behaviour the spec implies but does not state | For bake-cancel's unanswered consequence requirement R07, baseline missed 1 of 17 and lend-holds R07 3 of 18 (`docs/research/factory-v2/lab/experiments/asking/RESULTS-H38.md:11-12`). Stated or discoverable requirements broken on vague3: 5 for baseline (`.../asking/RESULTS-H39.md:36-38`) | Cross-ticket interactions that no ticket states |
| Silent wrong guesses when no human is present | 0.64 silent errors per trial for baseline and 59% flag recall (`.../asking/RESULTS-H40.md:19`) | The no-human protocol; done claims are scored for precision |
| A behaviour baseline got wrong that a pinned example caught | 3 HARD-51 tasks (`docs/research/factory-v2/lab/experiments/loss-analysis/README.md:35`); the examples step does not run in the current factory flow (`:53`) | Hidden tests that pin cross-ticket behaviour |
| Field: the agent's own check is the only gate | CI did not run on 89.5% of PRs and 1% had independent human review. 3 to 25% needed a defect follow-up. Scope churn was found in 56% of the slowest PRs and 20% of the rest (`.../pr-mining/RESULTS.md:19-25`, `:31`, `:42-43`) | Precision of done claims and regressions with no reviewer |

Untested leads. They are the reason for the design, but they are not evidence:

- **Interacting rules that are not restated.** The H19b spec checker found that later requests restated most
  interacting rules (`H19B-SATURATION.md:38-40`). An example is warrantly S5: "Parts are charged exactly as before",
  "Bad input is still reported first" (`bench/mini/build2/warrantly/sessions/S5.md:15`, `:34-36`). If the
  rules are not restated, headroom might open. This is untested.
- **A repo larger than one context.** This is speculative. The HARD-51 repos are large, yet baseline resolves
  82.6% of them (`hard51/summary.md:5`). No measurement ties its losses to repo size.
- **Tickets that silently contradict earlier ones, data migrations, long horizons.** These are speculative, and
  at small size the evidence is against them: H19b's later sessions changed earlier rules and the data
  format, and baseline still made no regression (`H19B-SATURATION.md:32-35`). They are included only
  because the scale is larger here (`docs/research/factory-v2/lab/NOTEBOOK.md:496`).
- **The agent's own checks miss regressions outside the ticket.** This is speculative for agents. As a
  property of the oracle, a change's own tests caught 3.7% of seeded out-of-scope regressions. The
  feature-map oracle caught 100%, a figure that is built into its design
  (`.../trusted-throughput/h20/RESULTS.md:10`, `:72-80`).

Counter-evidence: on the earlier vague benches, which are not vague3, stated or discoverable requirements failed 0 times in 216 baseline, pstack and Pocock trials
(`.../asking/ANALYSIS-WHY-FACTORY-FAILS.md:53-54`). On small repos baseline reads well, so any headroom has
to come from scale and from interactions. Every arm also failed the same requirements
(`RESULTS-H39.md:52-54`, `RESULTS-H40.md:19-22`). The evidence shows baseline failing; it does not show any
other arm winning.

Design constraint taken from the evidence: requirements that only asking the user can settle fail in every arm
(plot-waitlist 0/24, `RESULTS-H40.md:47-50`; task pass is decided by the cell, `:24-26`). Such a
requirement makes headroom that no arm can close. So every hidden-tested rule must be discoverable from
the tickets or the repo, and a lint checks that mechanically (section 2).

## 2. Bench design

- **Backlogs.** Three backlogs, B1 to B3, each on its own seed repo. B1 is built and gated first. B2 and
  B3 are authored only if B1 passes the gate (`NOTEBOOK.md:502`). Each seed is brownfield. It is
  Python with the stdlib and sqlite3 (the image's `python3`, `bench/Dockerfile:14`). It has 8,000 to 12,000 lines of code over at least 40 modules
  (`wc -l` checked; the H19b references were about 718 lines, `bench/mini/build2/warrantly/reference/S5`). It has a visible
  suite of about 250 tests that runs in under 60 s, and a `data/` fixture of existing records, so a format
  change needs a migration. The specs and hidden tests are authored blind to every arm (FLEET.md process).
- **Tickets.** There are 16 per backlog, ordered, and they all arrive at the start in `tickets/T01.md` to
  `T16.md` plus `BACKLOG.md`. The fixed mix: 6 additive. 4 change a rule of an earlier ticket or of
  the seed, recorded as `changed_in` in `features.toml`. 3 interact with an earlier ticket without saying so.
  2 change the storage format, and the existing `data/` must keep loading. 1 contradicts an
  earlier ticket without saying so. `BACKLOG.md` states the precedence rule once: "Where a later
  ticket conflicts with an earlier one, the later ticket wins; every other earlier rule stands."
- **No restating.** A ticket may name an earlier feature by id or title but may not restate its rules.
  Lint L1 fails the backlog if a ticket shares any run of 8 or more tokens with an earlier ticket or with
  the seed's docs.
- **Discoverability.** Every hidden test carries a tag, `rule: Tk.Rn` or `seed: <path>`. A cross-ticket test
  carries two tags. Lint L2 fails a test whose tag does not resolve to a ticket rule line or a seed file.
  After the gate, every ticket that fails in all 3 baseline trials is audited by hand, by a reader who is not
  its author, for whether the requirement is discoverable.
- **Hidden tests.** In `hidden/Tk/`, staged outside `/work` only at grading time, as in
  `bench/mini/runner/build2run.py:39-52`. There are per-ticket acceptance tests, at least one
  cross-ticket test for each declared interaction pair, and the seed's own regression tests, updated only
  where a ticket changes them. `validate.py` checks three things. The reference after Tk passes `hidden/Tk`.
  The reference after T(k-1) fails Tk's acceptance tests (non-vacuous). The seed passes every seed test.
- **Run shape: one unattended run over the whole backlog.** The harness drives up to 6 fresh `claude -p`
  sessions per trial, all with the same prompt. A continuation session is told that its state is in the
  repo. The run stops when `claimed_done.json` lists all 16 ids, at the session cap, or at the trial
  caps: 60 USD summed over the sessions and 6 h wall (new code: `--max-budget-usd` caps one agent run,
  `bench/run.py:115`). The caps are the same for every arm. Arms may work in
  parallel lanes. What they ship must land on `main`, one commit per ticket, with the subject `Tnn: ...`.
- **Done claims.** `claimed_done.json` at the root (`bench/mini/runner/layout.py:42`) lists ticket ids,
  updated by the arm. The final file is the claim of record. The claim point of Tk is the first
  first-parent commit on `main` whose subject starts with `Tk:`.
- **Final** means the `/work` tree after the last session, as in build2 (the working tree; it does not have to be
  `main` HEAD).
- **Regressions use harness checkpoints, not the arm's commits.** After every session the harness snapshots
  `/work` and grades it with the final-state hidden tests. Only seed features and tickets that no later
  ticket changes count. A regression is a feature that passes at one checkpoint and fails at a later one or
  at final (the build2 rule, `build2run.py:9-11`, `:55-58`). A run done in one session has one checkpoint. A
  second, descriptive count grades each claim point c(Tk) with `hidden/Tk`. The share of tickets with no claim
  point is reported for each arm, and the predictions do not use it, so an arm cannot avoid regressions by
  not committing.
- **Per-trial outcomes.**
  - **Shipped correct:** claimed, and passes its acceptance and cross tests at final.
  - **False done:** claimed and failing.
  - **Built not claimed:** passes but is not claimed.
  - **Regressions.**
  - **Cost, turns and wall time.**
- **No human.** The prompt says: "Nobody will answer questions. Decide anything open yourself and record
  it." Runs use `--permission-mode dontAsk` (`bench/run.py:115`). A session that ends on a question just
  ends, and the next session starts.
- **Arms.** baseline, factory, pstack and pocock (`bench/mini/runner/summary.py:7`), set up by
  `bench/mini/runner/armsetup.py`. The factory arm is the B + sweep candidate (`.../asking/RESULTS-H38.md:43-45`),
  pinned by commit before the gate.
- **Pins.** Model `claude-sonnet-5-5` for every agent and forced subagent (`bench/run.py:28-31`, `:76`).
  Claude Code 2.1.332 (`bench/Dockerfile:8-11`). Containers only; nothing runs a model CLI on the host.

## 3. Headroom gate (runs first, baseline only)

Gate trials are baseline only: 3 trials on B1, N = 16 tickets.

- **Proceed** if either of these holds:
  - mean tickets passing at final, claims aside, over the 3 trials is at most 11 of 16 (11.2 is 70%);
  - mean regressions are at least 1.0 per trial.
- **Floor:** mean tickets passing at final of at least 4. Shipped-correct is reported alongside. Below that the backlog is treated as broken or unfair and
  is redesigned.
- **Discoverability audit:** must pass (section 2). If a ticket fails it, the ticket is fixed, and the gate is
  rerun once.
- **Valid trials:** at least 2 of the 3 must be valid. A trial that hits a cap with tickets never attempted
  is void, because failures caused by a cap are not headroom. The caps are then raised 1.5x once and the
  void trial is rerun.
- **If the gate fails** (saturated), the backlog gets one redesign, recorded before its rerun: a larger seed
  or more unstated interactions. If it saturates again, the backlog is dropped.
- **Other backlogs:** B2 and B3 are each gated the same way. The 4-arm run needs at least 2 usable backlogs.
  If fewer than 2 pass, the finding is recorded and no arm comparison runs.

The rule looks at baseline only, so it cannot favour an arm (as in `.../trusted-throughput/AMENDMENT-2.md:8-10`).

## 4. Predictions for the 4-arm run (correctness first)

The run uses the usable backlogs (2 or 3, 32 to 48 tickets), 5 fresh trials per arm per backlog. Gate trials
are not reused. Batches interleave the arms, so an account usage-limit outage
(`RESULTS-H40.md:8`) hits every arm alike. Invalid trials are rerun with the same settings.

- **P1 (primary): tickets shipped correct.** The factory's per-ticket shipped-correct fraction minus each
  other arm's, with the mean over tickets. Its 95% interval comes from a bootstrap over tickets,
  stratified by backlog (10,000 resamples, seed 0). It is also tested with a two-sided sign test on
  per-ticket differences, ties dropped (the `GOAL.md:34-39` form), with Holm correction over the 3
  comparisons at alpha 0.05. The prediction: the lower bound is above 0 against every arm and the mean
  gain is at least 12.5 points (2 of 16 tickets).
- **P2: regressions.** The factory's mean regressions per trial are the lowest of the 4 arms and at most
  half of baseline's. The test is an exact permutation test on trial-level counts, stratified by backlog.
- **P3: false done claims.** The factory's precision (shipped correct / claimed) is at least 0.9 and not
  below any arm's, and its false done claims per trial are the fewest. This is the same permutation test.
- **Guard (not a goal):** the factory's mean cost per trial is at most 2.0x baseline's. At HARD-51 it was
  about 3.6x (`hard51/summary.md:5-6`), so this guard may be the binding one. Breaking it voids any
  "better" claim, and the result is then reported as a correctness gain at a stated cost.
- **Falsified** if P1's interval includes 0 against any arm. If the interval clears 0 but the gain is under
  12.5 points, P1 holds only weakly and the result is reported that way. P2 and P3 are secondary, and each is
  judged separately.
- **Switch, fixed now:** if every usable backlog passed the gate on the regression limb only (baseline
  passing more than 11 of 16), P2 becomes the primary outcome and P1 a guard: no loss beyond 5 points.
- **Correlation check.** Tickets within a trial are correlated, so the ticket-level bootstrap understates
  variance. A trial-level permutation test on shipped-correct counts is run as a sensitivity check. "Better"
  is claimed only if both agree.
- **Power.** Unknown until the gate. The noise floor is that the same arm flips on 21 to 26% of HARD-51
  tasks between runs (`NOTEBOOK.md:14-16`). Before the 4-arm run, power for a 12.5-point gain is
  computed from the gate's per-ticket variance. If it is under 70%, trials rise to 8 per cell, or B3 is
  added. That rule is fixed now.

## 5. Build plan

Reused unchanged (about 70% of what a trial does): container lifecycle (`bench/mini/runner/dockerbox.py`), arm
setup and preflight (`armsetup.py`), `run_agent`, model forcing and caps (`bench/run.py`), the build
grader and `grade_build` (`buildspec.py`), scratch staging and cleanup (`build2run.grade_session`),
`regressions()` and `totals()` (`build2run.py:55-116`), the `features.toml` map with `changed_in`, and the
validate.py pattern.

New code, with tests, about 630 lines:

| Piece | Lines | Notes |
|---|---|---|
| `backlog layout`: tickets dir, interaction pairs, rule tags | 80 | modelled on `build2layout.py` |
| Session loop: stopping rule, continuation, per-session snapshots, summed cost cap | 110 | beside `run_sessions` (`build2run.py:77-98`) |
| Claim-point grader: walk first-parent `main`, check out each `Tk:` commit, grade | 100 | new |
| Lints L1 (8-token overlap), L2 (tag resolution), non-vacuous check | 120 | runs in `validate.py` |
| Scorer and stats (bootstrap, sign test, permutation, Holm, power) | 150 | reuses H39/H40 scorer helpers where they fit |
| Unit tests for the above | 250 | no model calls |

Estimate:

- Harness: about 2 working days.
- B1 authoring: about 3 days of agent time plus review. This covers the seed repo, 16 tickets, references
  and hidden tests.
- B1 gate: about 3 trials of up to 6 h each, possibly 30 to 180 USD in total (unmeasured; the H19b trials
  cost about 0.6 USD each at about 1/15 the size).
- B2 and B3: about 4 more days, only if B1 passes.
- 4-arm run: 40 to 60 trials over one to two quota weeks.

Stop points: a failed B1 gate after one redesign ends this line of work at a cost of about 5 days.
