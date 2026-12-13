# D1 (continued): dissent and verification

Part two of [D1.md](D1.md), split to keep each file under 800 lines.

## Dissent (the strongest argument against the choice)

Minimal's case (minimal.md:97-181):
- **No memory component has measured benefit.**
  - HARD-51 shows that ceremony bought nothing at about 5.5 to 5.7 times the turns: 52.5 over 46
    graded trials (evidence.md:15) or 53.7 over 45 trials (paper/05-judgment-and-shipping.md:113),
    against 9.5 (F1).
  - On strong models, injected context helps little and raises cost: context files gave no general
    gain for about 20% more cost, and Cortex found little gain under a stronger model
    (memory-files.md:75-76, :488; docs/research/factory-v2/paper/01-model.md:45; abstracts only).
  - A plain notes file is a serious competitor (research/showcase.md:64).
  - The bet that matters is the T1 regression set in CI, not the ledger.
- **This design adds five concepts the agent and the director must learn:**
  - slug@rev ids;
  - suspect tags;
  - an evidence branch with three assurance modes;
  - origin hashes;
  - a fold digest.
- **Coverage entries can give false comfort.** A lock `covers` entry says that a locked case exists
  for `crit:x@2`, not that it tests it (T9).
- **The cheaper alternative might keep most of the value:** hash ids, a brief in the prompt, check
  runs, and suspect tags deferred until a loss is traced to a stale case (minimal.md:167).
- **The first adopter runs today with an untracked planning layer.** So "tracked on the integration branch" is a new
  habit imposed on the director, not a codification of the director's practice.

What would change this decision:
- If E4 shows no difference between the recall arm and the no-recall arm, and E3 finds no misses
  without the section:
  - keep per-event files and the brief;
  - drop origin hashing and suspect tags;
  - in modes Q and R, keep only check runs plus job-summary records, and keep the evidence branch
    for mode L.

## Verification

Dispositions of the verifier's 15 issues. D3, D4, D6, D7, D8 and D10 were revised while this pass
ran. Every anchor into them was re-checked against their text at the end of this pass; a later
revision of a sibling can move them again. This revision moves D1's own lines, so siblings that
cite D1 by line (D3.md:18; D7.md:66, :87, :98, :106; D4.md:698-702 already asks for this) should
cite D1 by decision number instead.

| # | Sev | Issue | Disposition | Where |
|---|---|---|---|---|
| 1 | high | Mode L on host B has no executor | **Accepted.** Records are keyed by the merge-result tree (D4.md:240-248), which `git merge-tree --write-tree` computes [I]. Merges are serial and happen only if `origin/<base>` still equals the tested base (D4.md:249-251). The host-B `factory drive` timer (D8.md:27) runs the post-merge check and pushes a durable `fx-ci` spool that replaces the artifact backfill. E12 measures how often `tree(head)` and the merge-tree result equal the landed tree | Decision 4; §10; E12, E13 |
| 2 | med | Cost table dishonest | **Accepted.** The mode-L gate row is unconditional and in runner minutes, with the restart rate from out-of-lane merges. Calls are show 0.3 plus note 0.5, about 0.8 (D10.md:545-546). A gate-induced repair row (S2, S4, S8) has an E3 and E4 target of at most 0.2 extra calls per PR | Per-PR cost; E3 |
| 3 | med | S4 lets self-written oracles count | **Accepted, modified.** Coverage is the lock's `covers` entries on active locked cases that meet C-ind; any other tag is "tagged, unverified". Instead of a tag-digest match, the lock carries the mapping, which also avoids a C-lock deadlock when a rev moves. C3's witness for a `check` event is recorder-signed evidence, never the builder session | Decisions 1, 3, 8; §10 (D3, D8.7) |
| 4 | med | No human-minutes row; ruling 5 should keep per-PR approval in mode L | **Partly accepted.** Human-minute rows are added for Q and R, for D4's mode-L default and for park-all. **Rejected:** "mode L keeps a per-PR approval" as the default. D4's revised director ruling 3 makes attested auto-merge outside high-blast scopes the default (D4.md:601-607), and D1 does not override D4's merge policy. Per-PR approval remains for director-authority ledger PRs in every mode, and for every PR under park-all | Per-PR cost; ruling 5 |
| 5 | low | "On main" | **Accepted.** "The integration branch" throughout, including ruling 1, the rejected alternatives and the dissent. The runner folds from `origin/<base>` | Header; decisions 1, 2; Why 1; ruling 1 |
| 6 | low | Turns figure needs denominators | **Accepted.** 52.5 over 46 graded trials (about 5.5 times) and 53.7 over 45 trials (about 5.7 times), each against 9.5 | Why 2; Dissent |
| 7 | low | Drop `--include-hook-events` from E1 | **Accepted.** The flag is kept only for the compact re-fire check | E1 |
| 8 | high | Mode-L fold undefined | **Accepted.** The fold is total and fail-closed: a contradiction gives `contradicted`, which parks serving tickets with X3. Mode L merges through D4's serial lane. T12 and T4 text says "detected and escalated, not prevented" | Decisions 1, 2, 4; S1; E14 |
| 9 | high | D1 and D7 disagree on the implicit schema | **Accepted.** One envelope with a typed `body` and one schema for C1. D7 was revised during this pass and now uses `imp:`, writes `applies.paths` directly (so the `scope.include` derivation is moot) and makes every implicit event code-owned; D1 adopts all three, including D7's `applies.exclude`, and drops its own tightening-implicit path in `check/`. §10 asks D7 to nest its fields under `body` and to drop head-side honouring of new `check` events | Decision 1; §10 |
| 10 | med | Signal key and contents | **Accepted.** D8's payload-derived key (D8.md:190); `delivery.id` stored for replay checks only; pointers, not text; no file for untrusted events (D8.md:186) | Decision 5; Rejected alternatives |
| 11 | med | Evidence can be forged | **Accepted.** A record counts only if its commit verifies under the `factory-ci` principal and its tree and inputs match. Recall renders enumerated fields only. The guard denies pushes to `factory-evidence`, `factory/state` and `refs/factory/**`, stated as defence in depth (D3.md:317); the binding controls are the session without a GitHub write token (D10.md:208) and the OS-user split | Decisions 4, 7, 9; §10 |
| 12 | med | Align ruling 5 with D4 | **Partly accepted.** Ruling 5 now follows D4 ruling 3, states that only mode Q (or D9 lane B) is sized for 10k PRs a month, and names host B as mode L's non-Actions host. **Rejected:** any default that differs from D4's current ruling, because D4 owns it | Ruling 5; decision 4 |
| 13 | med | Record lacks `patch_id` and check versions | **Accepted.** Both are in the record; D4 owns the patch-keyed stores (D4.md:127). Added to §10 | Decision 4; §10 |
| 14 | low | Stale citations | **Accepted.** D4, D10, D3, D8 and D6 anchors re-checked against the current files, including the D3 lines that moved in this pass | Throughout |
| 15 | low | Squash merges break signature authority | **Accepted.** `fx-ci` checks director signatures or an exact-head approval at merge time and records the result in `authority`. Ledger PRs outside `check/` land by merge commit only; anything else is "authority unverified" and fail-closed | Decision 9; ruling 2 |
