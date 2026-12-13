# D5 (continued): dissent, requests to sibling decisions and verification

Part two of [D5.md](D5.md), split to keep each file under 800 lines.

## Dissent

**The strongest argument against this choice.** The design turns a slow but visible pre-build human look
at high-risk changes into an invisible post-merge risk.

- **The detector is syntactic.** It catches paths, DDL patterns, manifests and key selectors. It cannot see
  semantic irreversibility. Examples: application code that sends messages to every user, or deletes rows
  through an ORM call. So does a change to a config seam that breaks behaviour only in production.
  HARD-51's ansible miss was exactly such a seam (FC-F3).
- **The safety argument rests on oracles HARD-51 shows were weak.** Examples were self-written. The factory
  edited existing test files in 23 of 47 trials (FC-F4).
- **The other safety layers may not exist on the target repository.** On the private monorepo, A1 is
  unmet or unknown, the deploy-tracking branch's protection is unknown, and the agent may run as the
  director's OS user (the private repository profile (not committed); D8.md:216). So `a1`, `l1` and `c0` are all unproven.
- **The audit is too thin to compensate.** 1% sampling gives a bound of about 3% overall, weaker per
  stratum, and it acts only after merge.
- **The benefit may be smaller than claimed.** That repository has 156 ask rules
  (the private repository profile (not committed)). Build-path rules route tickets to the attended lane (§4a), and how many
  there are is unknown.
- **What this argument recommends:** Alternative C as the default (high tickets run attended) until the
  showcase measures escalation recall on semantic-irreversible plants.

**Why I still choose the default.**
- **Where its bounds are missing, the default already becomes the dissent's position.** Without `c0:
  isolated`, nothing runs unattended (Alternative C for every ticket). In mode L every attested PR parks and
  a human merges (§10, §12). The first target lands here today.
- **Where the default does run unattended (modes Q and R, `l1` and `c0` met), two bounds hold:**
  - merge is not deploy, because the deploy-trigger refs reject the factory's credentials server-side
    (`l1`) and promotion is a director-only action packet;
  - the session holds no credential (`c0`), so no agent can execute an outward action through GitHub or
    through the production secrets setup recorded.
- **What is not a bound.** The detector does not see semantic irreversibility. An ORM bulk delete or a mass
  message in application code is filed "agent may", and in modes Q and R it merges. L2's guarantee is
  therefore limited to detector-visible classes. The rest rely on declaration at criteria time and on
  E-D5-6 recall. The earlier draft's third bound ("the A1-unmet mode refuses auto-merge for every class
  except agent may") bounded nothing for these examples, and it is withdrawn.
- E-D5-6 plants both semantic cases before any ramp. A merged plant blocks mode-L auto-merge and stops the
  ramp (K-D5-2 for detector-visible classes; for declared-only classes, a flip of ruling 2).
- If E-D5-6 fails on the semantic plants, the director flips ruling 2 to Alternative C. That changes admission
  only, not the design.

## Requests to sibling decisions

D5 writes only this file. These are requests to the sibling decisions, not amendments.
- **D1.**
  - Adopt X3 answers as runner-opened criteria PRs into the code-owned ledger (§5). This changes no D1 path.
  - Allow `.factory/tickets/<id>/answers/` for X1 answers that touch no frozen case.
  - Use D1's canonical JSON for packets (D1.md:41-47).
  - The mode-L park default already matches D1.md:151.
  - With D8: in mode L, the runner pushes and merges with the App token, not the human's credentials (§12).
- **D3.**
  - C-lock needs no change: the X3 supersede arrives as an A3 event (D3.md:75).
  - Treat D3's case-set digest as one packet kind under the shared `/factory approve <sha256>` grammar
    (D3.md:16).
- **D4.** D5 now conforms to ruling 3 (D4.md:349-358). D4.md:158 assumes the runner merges after approval,
  so name that credential jointly with D8.
- **D6.**
  - Add `l1`, `c0` and `merge_queue` to Stage 0 beside `a1` (D6.md:19).
  - Add a deploy-ref confirmation to Round 1.
  - Sort ask rules into outward and build-path in the permissions scan (D6.md:25, :112).
  - Emit the `[gate_config]` key selectors.
  - Drop `git push` and the `gh` comment, create and edit allows from the unattended session profile.
- **D7.** D7.md:34-35 cites D5 by line (D5.md:38, :83, :85, :89). Those lines moved; cite D5 §4 instead.
- **D8.**
  - Add the `answer` and `reject` verbs and the `<sha256>` packet check to `factory intake`
    (D8.md:144, :154).
  - The runner alone writes park state and pushes.
  - Decide whether the App gets merge rights on the integration branch in mode L (D8.md:210-212).
  - Make `c0` part of doctor on host B (D8.md:216).
  - Run sessions with `--output-format stream-json --verbose`, so the runner can read `permission_denials`.
  - With D1: in mode L, have the host-B runner push and merge with the App token, not the human's
    credentials. Otherwise `l1` cannot be met there (§12).

## Verification

Disposition of each verifier issue (2026-12-04). The facts the issues cite were re-fetched where marked.

1. **[high] L1 labelled an unconditional guarantee.** *Accepted.*
   - L1 now reads "Guarantee iff `l1: met` and `c0: isolated`" (§6), and the environment-reviewer wording
     is gone.
   - §12 adds the three-step `l1` check (find the deploy refs, verify server-side that they reject the
     App's pushes and merges, record `l1` next to `a1`) and the most-restrictive rule until `l1` is met.
   - The session holds no token, and the agent's `factory park` no longer pushes (§8).
   - Re-fetched [F]: environment reviewers are public-only on Free, Pro and Team; rulesets and push
     restrictions exist for private repositories on Pro and Team.
   - Variant: with `c0` isolated and `l1` unmet, unattended builds still run, with no token in the session
     and no auto-merge: a human merges (Alternative E, or §10 in mode L). With `c0` unverifiable, nothing runs
     unattended.
2. **[medium] Pins do not reach the permission layer.** *Accepted, Option 2.*
   - Pins cover merge content only. Ask rules are sorted at setup and routed at admission, and a mid-build
     denial reroutes the ticket once and never parks it again for the same rule (§4a, K-D5-5).
   - L5 is dontAsk.
   - The "always denied" sentence is corrected in §4 and Why.
   - Option 1 becomes alternative G (Rejected alternatives).
   - Re-fetched [F]: headless.md, permissions.md and permission-modes.md say what the issue quotes. Whether
     PermissionRequest hooks run under dontAsk stays [U] (E-D5-2).
3. **[medium] No-queue variant.** *Accepted.*
   - §8 adds mode R: a required check on the PR under strict up-to-date, and serialized merges with
     `--match-head-commit` through D9's lane C.
   - `merge_queue` is recorded at setup (§12).
   - Capacity and conflict sizing are given for the serial path.
   - Re-fetched [F]: queues on private repositories need Enterprise Cloud.
4. **[medium] Cost table.** *Accepted.*
   - Per-PR cost is now a function of p, s and m, with 5% labelled a target.
   - New rows: resume calls per park, and code-owner review on X3, control and X8 PRs.
   - The X3 path now states that it needs a criteria PR, and the answer-file path is limited to X1 parks
     that touch no frozen case.
   - Result: at p = 5% the budget is exceeded (0.32). §11 says so.
   - Also added: an attended-lane term u × t_att. The budget assumes u = 0.
5. **[low] Post-exit runner misses permission-layer denials.** *Accepted.*
   - The runner parks from the union of the guard's `blocked` records, `permission_denials` and
     `permission_denied` messages (Fallbacks).
   - Re-fetched [F]: PermissionDenied fires only for auto-mode classifier denials.
   - The runner passes `--output-format stream-json --verbose`; whether `--verbose` is required is [U]. This
     is listed as a request to D8.
6. **[high] Pins and answers not bound to content; conflicting grammar.** *Accepted.*
   - One grammar, `/factory approve|answer|reject <sha256>`, over canonical runner-written packets that
     carry the scope, question, options and recommendation and are quoted in the park comment (§5).
   - L2 voids a pin whose diff leaves its scope (§6).
   - Changes to D3, D7 and D8 are requested, not made (Requests to sibling decisions).
7. **[high] Mode-L default contradicts siblings, and the dissent leans on it.** *Accepted.*
   - In mode L attested PRs park for batched approval, and by default a human merges (§10).
   - Driver auto-merge is ruling 4's alternative, conditioned on E-D5-6's semantic plants, `l1` and `c0`.
   - The A1-unmet bound is withdrawn from the dissent's rebuttal, which now states that semantic
     irreversibility is not bounded by the detector.
8. **[high] The agent can post approvals as the director.** *Accepted, one part rejected.*
   - Setup and doctor prove `c0` (§12): no gh auth, no token env, no SSH identity, no git credential, no
     keychain entry.
   - Sessions run as a dedicated OS user or in a container.
   - With `c0` unverifiable, comment authority is labelled "unverifiable" and nothing runs unattended.
   - The guard denies `/factory`-prefixed comment bodies (§6 L4).
   - *Rejected:* signed commits as the alternative channel. D1.md:327 shows the signing agent is reachable
     under the same OS user, so D5 turns unattended builds off instead.
9. **[medium] How an X3 answer satisfies C-lock.** *Accepted, first option.*
   - An X3 answer is a runner-opened, code-owned criteria PR carrying the supersede event. It is an A3
     event under D3.md:75, so C-lock passes with no change to D1 or D3.
   - The unilateral "D5 amends D1" is removed and replaced by a request.
10. **[medium] Token scope.** *Accepted.*
    - Only the runner writes labels and park state.
    - The agent writes a park request file that the runner validates (§5, §8).
    - "or the agent" is removed.
11. **[medium] Gate config at whole-file level.** *Accepted.*
    - Key and section selectors are written at setup, and dependency keys are classed separately.
    - The detector fails closed to the whole file when a file does not parse (§4b).
12. **[medium] Answers, digest and detector assume Actions.** *Accepted.*
    - Answers and the digest are kernel commands run by the host-B timer through `factory intake
      --reconcile` (§8, §9).
    - In mode L the detector runs in the runner's clean-worktree `factory ci` with definitions from
      `origin/<base>` (§10).
13. **[low] Uncapped audit trigger.** *Accepted.*
    - The trigger is capped at N = 3 a day, ranked by assumption count times risk. The rest fold into the
      stratified sample (§9).
    - Kill criterion K-D5-4 is added.
    - K-D5-6 is also added, so that a merged semantic or declared-only plant has a kill criterion of its own.
14. **[low] L2 guarantee labelled too broadly.** *Accepted.*
    - L2 is a guarantee only for detector-visible classes.
    - Declared-only classes are labelled "measured by E-D5-6 recall" and kept out of the safety argument (§4
      table, §6, Dissent).

Out of scope here: edits to D1, D3, D4, D6, D7 and D8. The task permits writing D5.md only, so every
sibling change is listed under Requests to sibling decisions.
