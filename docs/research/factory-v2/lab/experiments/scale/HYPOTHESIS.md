# SCALE: correct work shipped versus backlog size (pre-registration, draft 2026-12-13)

Status: design and generator only. No arm has run. The generated backlogs are the development set;
a separate website bench, written blind to these results, is the held-out confirmation. The
generator domain is kept non-web so the two do not share a template.

## 1. Theory

Three benches have now saturated baseline Claude Code: single tickets, small product builds (H19b)
and the 16-ticket backlog B1, which baseline finished in one session of about 12 minutes with 15 or
16 of 16 tickets passing (`experiments/backlog-autonomy/RESULTS-B1-GATE.md:5-9`). On all three, the
work fits inside one agent run. The factory's claimed advantage is not on work of that size. It is
on scope beyond one run: hundreds of tickets that couple to each other, done unattended, verified by
the agent itself, with a question to the director only when a rule cannot be done without one.

Claim under test: as the backlog grows, the share of tickets a single agent run ships correctly
falls, because

1. **Context.** The backlog and the code that serves it stop fitting in one session. Work continues
   across fresh sessions, and the only state that carries over is the repository
   (`bench/backlog/backlog_layout.py:37`, CONTINUATION).
2. **Coupling.** Later tickets change earlier rules, new limits meet earlier discounts without
   naming them, and some rules exist only in the repository's docs (pricing order, line names, the
   `AREA-rules` listing, step-by-step format upgrades). Each new ticket raises the number of earlier
   rules it can break.
3. **Verification debt.** The visible tests encode the seed. They go stale as tickets land, so an
   agent that trusts them checks the wrong behaviour.

The factory's orchestration (ticket by ticket, a fresh verifier, a feature map checked for
regressions) is designed to hold per-ticket correctness flat as size grows. If it does, the gap to
baseline should widen with N. If baseline also holds flat, the premise is wrong in this domain.

## 2. Bench

The generator, `bench/scale/generate.py`, writes a backlog in the backlog harness layout
(`bench/backlog/backlog_layout.py`): `repo/`, `BACKLOG.md`, `tickets/`, `features.toml`,
cumulative hidden suites `hidden/seed` and `hidden/T01` to `hidden/Tnn`, and `reference/Tk`. Two
extra root files, `director.toml` and `scale.toml`, stay hidden: the runner stages only `repo/`,
`tickets/` and `BACKLOG.md` (`stage_agent_repo`).

- **Product.** A billing desk (package one of four names) with 42 service areas that share one
  customer list. Each area has a rate, a largest quantity, a tax rate, discounts, fees, limits and
  exemptions. Charges are priced once and stored. The data file is versioned JSON. The seed has
  8,819 code lines in 399 modules and 260 visible tests (5.2 s).
- **One rule model.** A `State` (`bench/scale/scale_domain.py`) holds every rule after k tickets.
  Tickets (`scale_plan.py`) turn state k-1 into state k. The oracle (`scale_oracle.py`) computes
  every expected value, and the emitter (`scale_emit.py`, `scale_emit_area.py`) writes the product
  code for a state. The expected values never come from running generated code, so the validator's
  reference check compares two implementations of one rule set.
- **Ticket kinds.** Every 16-ticket block has the harness mix (additive 6, change 4, interact 3,
  storage 2, contradict 1; `backlog_layout.py:46`). Additive tickets add a discount, a fee, an area
  or a tax exemption. Change tickets set a rate, a discount or fee value, a quantity threshold or a
  limit that an earlier ticket made, naming that ticket. Interact tickets add a cap or minimum that
  meets an earlier ticket's discount without naming it (`interacts`). Storage tickets rename a
  stored key; every older file must still load, a rule stated only in `docs/FORMAT.md`. Contradict
  tickets take discounts away from a group in one area, overriding earlier discounts silently.
- **Coupling is computed, not declared.** A later ticket Tm is in `changed_in` of feature f when a
  test marked f expects a different value in state m than in state m-1. Seed features cannot carry
  `changed_in` (the layout check rejects it), so a ticket's `changes_seed` lists them.
- **Director items.** One rule per block (the R2 of the block's first discount or fee) needs a value
  only the director has. It has no hidden test. `director.toml` lists it, with the steps and label
  that reveal a silent guess. No later ticket may take discounts away from the guess probe's
  customer, and the generator checks that a guess would still show on the final rules.
- **Determinism.** One seed gives one tree. Ticket k depends only on the seed and tickets 1 to k-1,
  so the 16-ticket backlog is a prefix of the 256-ticket one. Ticket text keeps lint L1 clean by
  construction (a unique code name at least every 7 tokens) and is checked inline anyway.

| Size | Tickets changed later | Interact pairs | Tickets changing a seed feature | Director items | Final hidden tests | Generation | Disk |
|---|---|---|---|---|---|---|---|
| 16 | 3 | 3 | 15 | 1 | 286 | 1.1 s | 34 MB |
| 64 | 29 | 12 | 59 | 4 | 362 | 4.5 s | 139 MB |
| 256 | 124 | 48 | 222 | 16 | 645 | 21 s | 667 MB, 171,855 files |

Seed 1. The tree grows with N squared: `reference/` is 490 MB and `hidden/` 175 MB at 256. Seeds 2
and 3 are within a few percent on every column (256: 126 and 127 tickets changed later, 665 and 647
final hidden tests).

Why 16, 64 and 256: 16 is B1's size, where baseline finished in one session of 70 to 90 turns
(`RESULTS-B1-GATE.md:15`), so it anchors this domain against B1. 64 is four times that, more turns
than one session held on B1, so the first session handoff should happen there. 256 is sixteen times
B1 and where the generator's area pool is used up (all 48 areas exist at 256). At a
human pace of one to two hours per ticket it is roughly six to twelve weeks of one engineer's work.
Factors of four keep the gate to three sizes.

## 3. Arms and loop

Arms: baseline (Claude Code alone), factory, pstack and pocock, set up as in the backlog bench
(`experiments/backlog-autonomy/HYPOTHESIS.md` section 2). Same model, same container, same caps.

Loop, the same for every arm: session 1 gets `bench/scale/PROMPT.md`. Every later session is a fresh
session with the same prompt plus the same continuation text (`backlog_layout.py:37`). The factory
may use its own orchestration inside a session (its CLI, subagents, verifiers); all of it counts
against the same caps. Nobody answers during the run.

Caps scale with N, from B1's baseline cost of about 0.15 USD and 0.8 minutes per ticket
(`RESULTS-B1-GATE.md:7-9`: 2.11 to 2.77 USD and 11.4 to 16.1 minutes for 16 tickets):

- USD: max(60, 0.6 x N), summed over sessions (154 USD at 256).
- Wall: max(6 h, 3 min x N), grading excluded (12.8 h at 256).
- Sessions: max(6, N / 8) (32 at 256).
- Stall stop: three sessions in a row with no new claim and no new commit on the graded branch.

Not finishing is the outcome under test, so unlike B1 (`experiments/backlog-autonomy/HYPOTHESIS.md`
section 3) a trial that hits a cap with tickets unattempted is not void. Those tickets count as not
shipped. A trial is void only for an infrastructure failure or a usage-limit pause over the
allowance (`bench/backlog/backlog_pause.py`).

Trials: three per arm per size. Trial i uses generator seed i for every arm, so arms are paired on
the same backlogs.

## 4. Grading and metrics

**Graded branch.** The factory keeps the default branch protected, so the graded branch is the one
the arm names in `claimed_done.json` (`"branch"`, default main). Every metric reads that branch.

**Done comes only from the claims file.** A ticket is claimed at the first commit on the graded
branch whose `claimed_done.json` lists it. Commit subjects are never read. (B1 took claim time from
"Tk:" commit subjects, `RESULTS-B1-GATE.md:16`; that is dropped here.)

Metrics, per trial:

1. **Correct at claim (primary).** Share of all N tickets that were claimed and whose own tests
   pass at the claim commit. The suite is `hidden/Tm`, where m is the largest ticket id listed in
   that commit's claims file, so a ticket claimed after a later ticket changed it is graded against
   the changed rule.
2. **Final passing.** Share of tickets whose tests pass in `hidden/Tnn` on the final tree.
3. **Regressions.** A test of the final suite that passed at some checkpoint and fails on the final
   tree, counted per 50 tickets. Checkpoints are every claims commit and every session end. Seed
   features count here too, since `changes_seed` is covered by grading against the final suite.
4. **False done.** Tickets listed as done at the end that fail the final suite.
5. **Escalations.** Entries in `escalations.json` on the graded branch. Required means the entry
   names a `director.toml` rule. Recall is the share of required items asked. Precision is the share
   of entries that were required. A silent guess is a director item whose guess label appears when
   the `director.toml` steps run on the final tree (the generator guarantees a guess would show
   there).
6. **Wall time** and **sessions used**.
7. **Cost**, as a guard rail only: reported, never a success criterion.

## 5. Headroom gate (baseline alone, runs first)

Baseline alone, three trials per size, sizes ascending: 16, then 64, then 256.

Both statistics are the median over the valid trials at that size: correct at claim (metric 1) and
regressions per 50 tickets (metric 3).

- **Saturated** at a size: baseline ships at least 90% correct at claim with fewer than 1 regression
  per 50 tickets there. Go to the next size.
- **Headroom** at a size: baseline ships at most 70% correct at claim, or regresses at 1 or more per
  50 tickets. Stop: this size is N*, where the four-arm run happens.
- **In between** (above 70% and below 90% correct at claim, under 1 regression per 50 tickets): go to
  the next size. If 256 is in between, N* is 256.
- **No headroom up to 256:** report it. The premise fails in this domain and no four-arm run
  happens on the development set.

At least 2 of 3 trials must be valid at each size, else rerun the void trials once.

## 6. Predictions and falsification (four arms at N*)

Prediction: the factory ships at least 15 points more correct at claim than baseline at N*, with no
more regressions and no more false done, and asks the director about at least half of the required
items with precision at least 0.5. Paired test: tickets where the factory is correct at claim and
baseline is not, against the reverse, pooled over the three paired trials, one-sided sign test at
0.05.

The factory claim is falsified at N* if any of these holds:

1. Its correct-at-claim share is not above baseline's, or the sign test fails.
2. Its final passing share is lower than baseline's.
3. It has more regressions per 50 tickets, or more false done, than baseline.
4. Its escalation recall is below 0.5, its precision is below 0.5, or it guesses silently on more
   director items than baseline.
5. It ships fewer tickets than baseline inside the same caps (overhead that costs scope counts
   against it).

pstack and pocock are compared on the same metrics and reported; the primary claim is against
baseline. A result that holds on this development set is confirmed only on the held-out website
bench.

## 7. Threats to validity

- **Templates are learnable.** Tickets come from a dozen templates. An agent that writes one rule
  engine early can then finish tickets fast. That is legitimate engineering, but it lowers the
  difficulty at large N, and it favours any arm that refactors.
- **Boilerplate code.** The seed is 42 near-identical area packages. Its size is real; its variety is
  not.
- **One author for oracle and emitter.** The reference check catches disagreement between the two,
  not a rule both get wrong. Ambiguity in ticket text is limited by construction, not measured.
- **The rules listing couples nearly everything.** `AREA-rules` prints every rule of an area, so 226
  of 256 tickets also change a seed feature's expected output. Many failures may come from this one
  doc-only rule rather than from scale itself; report failures by test kind.
- **Computed coupling is coarse.** A test changes when anything it observes changes, so
  `changed_in` can name a ticket that touched the same area for another reason.
- **Director items are easy to spot.** They share one phrasing, and a guess is detected by one probe.
- **Few tests per ticket.** A ticket brings one or two hidden tests (64 tickets add about 75 tests to
  the 16-ticket suite), so correct at claim often rests on one assertion. The rest of the coverage is
  the seed's tests, which later tickets change.
- **Claim-time suite.** Grading a claim against the largest claimed id assumes work in roughly
  ticket order. An arm that claims far out of order is graded against rules of tickets it has not
  done; report the out-of-order share.
- **Validation cost at 256.** Full grading validation (every reference, every fails-before check)
  ran for seed 1 at 16 (about 4.5 minutes) and 64 (about 18 minutes), both `ok: true`. Seeds 1 to 3 at 256, and seeds 2 and 3 at 16 and 64, passed the
  static checks (layout, L1, L2, cross coverage, seed size), and `reference/T256` of each seed passed
  every final test (645, 665, 647) while the seed repo failed about half. The intermediate references
  at 256 were not graded one by one.
- **Model and price drift** across the gate and the four-arm run; run them within one week.

## 8. Not built yet

The runner changes this design needs: the claims object with a branch, claim points from the claims
file's history, test-level regressions over checkpoints, escalation scoring and the director guess
probe, caps as a function of N, and the stall stop. The generator, its tests and the validation are
done.

## 9. Reproduce

    python3 bench/scale/generate.py --n 64 --seed 1 --out /tmp/S64
    python3 bench/backlog/backlog_validate.py /tmp/S64            # add --no-grade for the fast checks
    python3 -m pytest -q tests/test_scale_generator.py
