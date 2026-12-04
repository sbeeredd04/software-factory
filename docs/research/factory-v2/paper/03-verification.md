# Part 3: Verification, the foundation

[Index](README.md)

## 7. Verification: the foundation

### 6.1 The problem

No design or agent quality removes the need to run checks. Verification must answer two different questions:
- **(V1) No regression.** Everything that held still holds.
- **(V2) Conformance.** The new behaviour matches the spec and the goal.

V1 and V2 need **different oracles**. Mixing them is where agents fool themselves.

### 6.2 Oracles

Test oracle problem: Barr et al. 2015, IEEE TSE (recalled, unverified).

| Oracle kind | Source of "correct" | Used for |
|---|---|---|
| Specified | Acceptance examples from an independent source (A6) | V2 for features and bugs |
| Witness | The pre-fix failing run | V2 for bugs; also a regression guard afterwards |
| Regression | The existing suite | V1 |
| Differential or snapshot | The previous version of the code: old ≡ new on a corpus (golden master or characterisation tests; Feathers 2004 (recalled, unverified)) | V1 on everything out of scope; V2 for refactors |
| Implicit | Crashes, exceptions, sanitizers, type errors, accessibility violations, console errors | V1 and V2, at no cost |
| Metamorphic or property | Relations that must hold, such as round-trips and invariants | V2 strength, and recurring bugs |
| Fitness function | Thresholds: latency, complexity, layering, dependency rules | Quality attributes |
| Visual | Screenshot diff against a baseline (out of scope); spec plus human sign-off (in scope) | UI |
| Human | The developer reads the certificate | In-scope intent questions only |

### 6.3 The partition theorem (V1 without a spec)

Let Scope(Δ) be the set of features the ticket intends to change, taken from F and the ticket's In/Out. Suppose that:
- for every f ∈ Scope(Δ), f's specified oracles pass;
- for every f ∉ Scope(Δ), the differential oracle old ≡ new passes on f's corpus.

Then there is no unintended behaviour change, **relative to the corpus**.

*Proof.* Direct, by cases on f.

*Limits:*
- inputs outside the corpus;
- non-determinism (A2);
- behaviour not tied to any feature.

The point is that out-of-scope behaviour needs **no spec**: the old code is the oracle. Only intended changes need a human-sourced spec. The feature map is what makes the partition computable. Strength is measured by mutation score and corpus coverage.

### 6.4 Environment as a first-class artifact (A7)

The project's verification harness is generated once and maintained like code, following pstack's create-verification-skill (skills/create-verification-skill/SKILL.md). It has these parts:

| Part | Contents |
|---|---|
| Launch | Build and start from an empty data dir, with migrations and seed data. "Ready" means usable, not just that a process answers. |
| Doctor | A read-only check: is this instance worth driving? |
| Drive | Real commands or selectors: CLI or PTY, HTTP, browser or CDP for web and Electron. |
| Observe | Exit codes, response bodies, logs, screenshots, database state. |
| Isolate | Per-agent ports and data dirs, so parallel agents don't collide. |
| Teardown | Remove everything Launch created. |
| Reproducibility | Pinned toolchains and lockfiles, a container or devcontainer, test credentials only. |
| Speed | Warm caches and prebuilt dependencies. flipt-3d5a died on a 31-minute cold Go build under emulation. |
| Time budget per tier | Fast: static checks plus unit tests on touched features. Full: everything plus E2E and visual. Nightly: mutation and performance. |

**Rule.** If the project cannot verify, the first ticket builds verification. Nothing else is accepted until the harness passes its doctor check.

### 6.5 Visual verification

- Capture with Playwright or CDP at a fixed viewport, with time frozen and animations off. Without that, screenshots are flaky and violate A2.
- **Out-of-scope screens:** perceptual diff against a baseline (differential oracle).
- **In-scope screens:**
  - accessibility and console checks (implicit oracles);
  - a vision-model check against the spec, which is advisory;
  - the screenshots attached to the certificate for the developer.

  The vision verdict never blocks alone.

### 6.6 Verifying the verifier

- **Witnesses** (A4): every check has been seen failing.
- **Mutation score** over the touched regions: does the suite catch injected bugs?
- **Flake detection:** rerun on failure, and quarantine anything inconsistent.
- **Canary regressions:** periodically inject known bugs and confirm the gate catches them. Gate health is a tracked metric.
- **Honest scope.** Every verdict lists what was verified, what was not, and under which bounds (pstack's create-formal-verification-skill: "Honest about scope").

### 6.7 Verification coverage as the factory's real assurance

    Assurance(Δ) = (features with runnable obligations / features touched)
                 × oracle strength (mutation score)
                 × determinism

The certificate reports all three. An uncovered feature is reported as **unverified**, never as passing.
