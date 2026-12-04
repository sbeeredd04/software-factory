# Part 1: Problem, error classes and formal model

[Index](README.md)

## 1. Problem

A developer's intent I is informal, partial and changes over time. They want a codebase C_t that, at every step:
- does what they meant;
- ships without rework;
- keeps doing so as I changes.

They also want to spend as little attention as possible.

An LLM agent is a stochastic program writer with these limits:
- its context is bounded;
- it follows instructions probabilistically, and less well as instruction text grows;
- it has no memory beyond what is written down;
- it is weak at noticing when a task is underspecified;
- running code is the only reliable way it can check its work.

**Definition.** A software factory is a control system around such an agent. It turns changing intent into verified code changes. It asks the human for information only where information is missing, never for labour.

**Scarce resources:**
- human attention;
- model context (tokens and calls);
- evidence (executions and checks).

## 2. Three ways to be wrong, and the precondition under all of them

1. **Capture error.** Intent never reached the record, or reached it wrong. This includes wrong assumptions.
2. **Enforcement error.** The record says X, and code that doesn't do X shipped anyway. This includes vacuous checks and bypassed gates.
3. **Persistence error.** Something that once held was later lost or silently overwritten. This is drift.

**Precondition: verifiability.** Classes 2 and 3 are controlled only by running checks. A check that cannot run in the project's environment is prose, not an obligation. Every guarantee below is therefore bounded by verification coverage: what can be run, how strong the oracle is, and how deterministic the run is (§7).

## 3. Design filter: information or guarantee

A component survives only if it supplies at least one of:
- **(I) information** the model cannot derive from the repo plus the ask: intent, principles, decisions, history, approved assumptions;
- **(G) a guarantee** the model cannot give itself: determinism, independence, persistence, blocking, an environment where checks can run.

Process prescription fails the filter. That was 43% of factory tool calls in HARD-51.

**Evidence, both ways:**
- Context files "did not generally improve task success" and cost +20%, but helped for non-standard practices (2602.11988 (abstract)).
- AGENTS.md was associated with 28.6% lower median runtime and 16.6% fewer output tokens (2601.20404 (abstract)).
- No measurable correctness effect over 288 runs (2607.27250 (abstract)).
- Spec-first test generation gave +9.8 points in bug detection (2608.17177 (abstract)).
- Scaffolds mostly move cost, not pass rate (2607.22585 (abstract), 2609.40303 (abstract)).

## 4. Formal model

| Symbol | Meaning |
|---|---|
| C_t | Code state |
| L_t | Ledger: an append-only event log of intent (specs, principles, decisions, assumptions, features) |
| o = (φ_o, src_o, kind_o, status_o, w_o, env_o) | An obligation: a predicate over code states, its provenance, its oracle kind (§7.2), whether it is active, a witness, and the environment it runs in |
| A_t | Active obligations |
| Gate(C) | ⇔ ∀ o ∈ A_t : φ_o(C) |
| D_t | Drift = { o ∈ A_t : ¬φ_o(C_t) } |
| F | Feature map: features ↔ code regions ↔ obligations ↔ intent entries |

**Assumptions** (engineering obligations, each of which can fail):

- **A1 Exclusive gate.** Every change to the protected branch passes Gate. Enforced server-side: branch protection plus CI.
- **A2 Determinism.** φ_o is a function of C and env_o. Flaky obligations are quarantined out of the gate.
- **A3 Append-only ledger.** Removing an obligation takes a logged supersede event with authority.
- **A4 Witness.** An obligation is admitted together with a witness w_o such that ¬φ_o(w_o). For a bug, the witness is the pre-fix code.
- **A5 Turn control.** No turn ends while a run is in a non-terminal state. This needs a Stop hook; whether Stop fires in -p is undocumented and must be tested.
- **A6 Independent oracles.** An obligation's oracle comes from one of:
  - the developer;
  - a simulator or held-out source;
  - a separate context that has not seen the implementation;
  - the previous version of the code (regression and differential oracles).

  It never comes only from the implementing context, which excludes the circular case.
- **A7 Runnable.** env_o exists, can be reproduced from the repo, and has a doctor check.
- **A8 Authority.** Some ledger events (supersede, principle change, irreversible action) are valid only with an authority event from the developer, or from a delegate the developer named. Escalation (§9) is how the agent obtains one.
