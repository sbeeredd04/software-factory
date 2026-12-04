# Part 2: The kernel as a monitor, and the theorems

[Index](README.md)

## 5. The kernel as a monitor: constrain states, not paths

The Turing-machine reading:
- The LLM's bounded context is the finite control, the head.
- The repository plus the ledger is the tape.
- An LLM with external read/write memory can be computationally universal. Schuurmans 2023 (arXiv 2301.04589) shows one specific model plus associative memory exactly simulating a universal Turing machine.

So durability has to live on the tape. Whatever is only in the head is lost at compaction or when the session ends.

**What to restrict.** There are two ways to govern an agent:

- **Path constraint.** Prescribe the trace: ground → intake → plan → build → verify → integrate → report → done. The current kernel has 10 phases (runs.py:23-35). This restricts *how* the agent works, it costs calls, and it is what HARD-51 punished.
- **State constraint.** Specify which durable states are admissible, and leave the agent free between them.

**Safety and liveness.** Every property is the intersection of a safety property and a liveness property (Alpern and Schneider 1985).
- A safety property says nothing bad ever happens.
- A liveness property says something good eventually happens.

Execution monitors, of which Claude Code hooks are an instance, can enforce only safety properties, and not every one of them (Schneider 2000). Bounded liveness, "within k steps", is a safety property: a missed deadline is a finite bad prefix (Schneider 2000, discrete steps).

**Consequences:**
- **M1.** State every factory guarantee as a safety property:
  - "never commit a state that fails Gate";
  - "never write frozen examples";
  - "never supersede without authority";
  - "never end a turn in a non-terminal state".
- **M2.** Turn liveness into bounded safety with **fuel**: within k attempts or T seconds, reach accepted or escalated. The kernel already has a verify attempt budget (runs.py:241-253).
- **M3. Maximal permissiveness.** A monitor that blocks exactly the actions completing a bad prefix lets through every trace that satisfies the specification. The agent is restricted exactly as much as the specification requires, and no more. Any order of reading, editing, testing, delegating or exploring is allowed.
- **M4. A small evidence machine** replaces the phase machine. A ticket moves through states that each need **evidence**:

      open → frozen        needs witnessed, independent oracles (A4, A6)
      frozen → verified    needs Gate pass in env (A7)
      verified → shipped   needs a certificate (§10)
      any → escalated      needs a recorded reason
      any → superseded     needs authority (A3)

  Between states the agent does anything; the head is unrestricted. Request types (feature, bug, refactor, spike, design, performance) differ only in **which oracle kinds their freeze requires** (§7.2), not in workflow. That is how one machine stays general: the variation lives in the obligation type system, not in per-type pipelines.
- **M5. Durability by event sourcing.** Kernel state = fold(event log). Any session on any machine that replays the log reaches the same state.
  - If the log is a grow-only set of uniquely identified events, and supersede is a tombstone, merging logs from parallel branches is a join on a semilattice: commutative, associative and idempotent (CRDTs, Shapiro et al. 2011; the names G-Set and 2P-Set are from INRIA RR-7506).
  - Parallel agents on separate branches can then merge intent without conflicts.
  - *Current gap:* ids are max+1 (intent.py:82-84), so two branches appending at the same time both create the same id. The fix is collision-free ids, such as a session plus counter, or a content hash.
- **M6. Contracts, not scripts.** The agent is the unknown statement S in a Hoare triple {P} S {Q} (Hoare 1969). The factory specifies P (the ledger and a frozen state) and checks Q (the gate) at run time. It never writes S.
- **M7. Hierarchy and concurrency.** Tickets are independent machines running concurrently. Features give the hierarchy (statecharts, Harel 1987). Claims and leases serialise only shared regions of F.

## 6. Theorems

Each holds under the assumptions it names.

**T1 No silent drift.** Under A1–A4, D_t = ∅ for all t.

*Proof.* Induction on commits; admissions carry witnesses; removals are logged supersedes. ∎

*Prediction.* Regressions of captured requirements are exactly 0. Any observed regression falsifies one of the assumptions.

**T2 Non-vacuity.** Every active obligation excludes at least one state. This guarantee is weak; strength is measured by mutation score (DeMillo, Lipton and Sayward 1978).

**T3 Clean termination.** Every run reaches accepted or escalated; none ends with work running.

*Method.* Model-check the evidence machine (M4) in TLA+, with A5 and fuel (M2) as assumptions.

**T4 No silent contradiction.** An unsatisfiable pair of obligations ends either in escalation or in a logged supersede.

**T6 Separation of guarantee and performance.** Given a fixed ledger, the set of committable states is independent of:
- the loader;
- the scheduler;
- prompts;
- model choice;
- advisory lenses.

These change only the cost of reaching a state. Anything that **admits** an obligation, including a lens that writes a fitness function, belongs to the capture layer and does change what counts as correct.

**T7 Budgeted loading.** If relevance is weighted coverage of the F-linked obligations and principles, context selection under a token budget B is budgeted maximum coverage. Greedy with partial enumeration achieves (1 − 1/e) (Khuller, Moss and Naor 1999). Plain greedy has no constant factor. Context per change is O(B), whatever the repository size.

**T8 Safe selection.** If F's code → obligation edges come from coverage of deterministic tests, then running the tests that traverse modified code is safe under controlled regression testing (Rothermel and Harrold 1997). Config, data and environment changes fall outside the guarantee. Default: the gate runs everything.

**T9 Drift detection is complete on the structured fragment.** Doc claims that reference identifiers can be checked for existence and consistency. Free prose cannot be checked.

**T10 Monitor sufficiency** (§5).
- The guarantees M1 states are safety properties, so hooks plus server CI can enforce them.
- Liveness is enforced only in its bounded form (M2).
- The restriction is maximally permissive (M3).

**T11 Partition** (§7.3).

**T12 Mergeable ledger.** With collision-free ids and tombstone supersedes, merging ledgers is a join on a semilattice (M5).

**T13 Residual risk.** Assume A1–A7 and the partition premise of T11 for a change Δ. If a defect introduced by Δ reaches the protected branch, it lies in at least one of:
- (a) a wrong or missing in-scope oracle (the spec did not say what was meant);
- (b) a wrong or unrecorded assumption;
- (c) behaviour on inputs outside the corpus;
- (d) behaviour not tied to any feature in F.

*Proof.* Contrapositive of T11. If none of (a)–(d) holds, every in-scope behaviour is fixed by a correct passing oracle and every out-of-scope behaviour by old ≡ new on a corpus that contains the input, so no defect is introduced. ∎

*Consequence.* (a) and (b) are exactly what the certificate (§10) lists; (c) and (d) are what verification coverage (§7.7) measures. So the certificate plus the coverage numbers are a sufficient review surface for the human, relative to these assumptions. Whether humans review that surface better than they review diffs is an empirical question (H-place, §14).

**P5 Auditable autonomy.** This is a proof obligation on the design, not a theorem. Every behaviour-relevant choice must be:
- determined by L;
- derived from C with evidence; or
- recorded as an assumption.

H-silent measures how often this fails.
