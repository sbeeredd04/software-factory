# Factory v2 architecture

The whole factory on one page. The core, the first modules and a small benchmark are built;
the binding detail is in [SPINE.md](SPINE.md), and what is built or deferred is in
[TRACKER.md](TRACKER.md). The picture below also shows parts that are not built yet.

Legend: labels in brackets are feature IDs from [TRACKER.md](TRACKER.md). The letter is the
group: C core, I intent, V verification and autonomy, Q code quality, X developer experience,
S skill craft, E event-driven, D install, M product and marketing, B benchmarks, L later.
Numbers 1-9 in "Principles" lines refer to [PRINCIPLES.md](PRINCIPLES.md).

## Module model

Principles: 4, 5.

- The core is small and changes rarely: setup (C2), the module contract (C1), config and
  overrides (C3), the context router (C6), the run record (C8), the permission profile (C10) and the loop (C5).
  Two workflows on top of the loop are core too, since they need no install of their own:
  stacked pull requests (`factory:stack`, E8) and promoting lessons (`factory:improve`, L1).
- The first modules are `factory-design` (code slop and design smells, Q1 and Q2),
  `factory-ship` (V8) and `factory-bugs` (E7).
- Every other capability is a module. A module has a manifest naming its version, the core
  range it needs (`requires_core`), the modules it depends on, and what it adds: skills,
  hooks, agents, checks, policies.
- Modules install, update and uninstall on their own, through setup, without editing the core.
- Project choices live in overrides that updates never touch (C3).
- A module's instructions load when a step needs them, never all at session start (C6).

## The stack

Principles: 1, 4, 6. Every factory skill and prompt is held to the S group (principle 9).

```mermaid
flowchart TB
    dev([Developer])

    subgraph D["D Install"]
        install["Copy-paste prompt, plugin, verified bootstrap (D1-D4)"]
    end

    subgraph X["X Developer experience"]
        menu["Config menu mod (X1)"]
        rec["Claude Code config recommender (X2)"]
        status["Status and evidence view (X3)"]
    end

    subgraph E["E Event-driven"]
        events["Issue, PR, comment, CI failure, tracker item (E1, E5)"]
        trust["Trust boundary: author check, events as data (E6)"]
        reviews["Review intake: comments and bots (E4)"]
        bugs["Bug reporting into reproducible issues (E7)"]
    end

    subgraph C["C Core"]
        entry["Factory entry point (C4)"]
        setup["Setup and doctor (C2)"]
        contract["Module contract (C1)"]
        config["Config and overrides (C3)"]
        router["Context router (C6)"]
        runrec["Run record: state, claims, budget, resume (C8)"]
        perms["Permission profile: routine commands never prompt (C10)"]
        loop["Factory loop (C5)"]
        nextpick["factory next: pick the next workable ticket"]
        stackpr["Stacked PRs: factory:stack (E8)"]
        improve["Lessons and factory:improve (L1)"]
    end

    subgraph I["I Intent, tracked in the repo (C9)"]
        bmad["BMad v7 intake: spec and tickets (C4)"]
        record["Intent record: living spec plus principles (I1, C7)"]
        capture["Prompt capture (I2)"]
        examples["Frozen acceptance examples (I3)"]
        mismatch["Mismatch surfacing (I4)"]
    end

    subgraph V["V Verification and autonomy"]
        gates["Gates outside the change's reach (V1)"]
        evals["Eval designer and runner (V2, V3)"]
        strength["Check strength (V4)"]
        tiers["Risk tiers (V5)"]
        promote["Corrections become checks (V6)"]
        secrets["Secrets guard (V7)"]
        ship["Ship readiness check (V8)"]
    end

    subgraph MODS["Other modules"]
        merge["Issue-to-merge and merge policy (E2, E3)"]
        unslop["factory-design: unslop, smell audit, refactor, patterns (Q1, Q2)"]
        policy["Policy switches (Q3)"]
        later["Codebase map and board (L2)"]
    end

    subgraph S["S Skill craft"]
        craft["Authoring standard, skill evals, slop lens, setup quality (S1-S4)"]
    end

    cc["Claude Code: skills, hooks, subagents, plugins, mods, headless"]

    subgraph B["B Benchmarks, in bench/, one Docker container per trial"]
        harness["Harness (B1)"]
        benches["SWE-bench Pro V2, SlopCodeBench, intent suite (B2-B4)"]
        arms["Arms: vanilla, factory, pstack, superpowers, BMad, spec-kit (B5)"]
    end

    subgraph M["M Product and marketing"]
        brand["Name and design (M1)"]
        results["Results page, site, blog (M2-M4)"]
    end

    dev --> install --> setup
    dev --> entry
    dev --> X
    dev -. every prompt .-> capture
    X --> config
    events --> trust --> entry
    reviews --> trust
    dev --> bugs --> events
    setup --> perms --> cc
    ship --> merge
    entry --> bmad
    entry --> loop
    bmad --> record
    capture --> record
    record --> examples
    record --> loop
    setup --> contract --> MODS
    contract --> V
    config --> MODS
    config --> V
    policy --> loop
    router --> loop
    runrec --> loop
    loop --> V
    loop --> merge
    loop --> nextpick --> loop
    loop --> stackpr
    loop -. hard run leaves a lesson .-> record
    improve --> record
    unslop -. before verify .-> V
    examples --> gates
    tiers --> merge
    gates --> mismatch
    mismatch -. one focused question .-> dev
    craft -. every skill and prompt .-> C
    craft -. every skill and prompt .-> MODS
    C --> cc
    MODS --> cc
    harness --> benches
    harness --> arms
    arms -. runs .-> cc
    benches --> results
    brand --> results
```

B1 and B2 have recorded runs. The numbers, and the limits on them, are in
[../RESULTS.md](../RESULTS.md). B3, B4 and B5 have not run. The baseline rate on HARD-51 is
possibly contaminated (17 of 94 trials flagged, 7 baseline and 10 factory).

## The loop (C5)

Principles: 2, 7. Derived from v1's orchestrator duties: ground first, own the loop, continue
within the approved scope, scale ceremony to risk, escalate instead of deciding alone. Every
step writes the run record (C8), so a killed run resumes or cleans up its branch, and two
runs never hold the same ticket.

```mermaid
flowchart TB
    start([Developer prompt or trusted event])
    idle([Idle: no approved work])
    ground["Ground: intent record version, principles, repo and base state"]
    claim{"Ticket free to claim?"}
    intake["Intake: BMad writes the ticket with frozen acceptance examples"]
    plan["Plan, scaled to the risk tier"]
    build["Build: dispatch workers"]
    verify{"Verify independently against frozen examples and gates"}
    budget{"Attempt budget left?"}
    rerun["Re-run and quarantine flaky checks"]
    integrate{"Integrate to the integration branch: clean and base unchanged?"}
    report["Report: done, next, blocked, evidence"]
    human([Developer: one question, a recommendation, evidence])
    park([Parked: waiting for an answer])
    closed([Closed with a reason])

    start --> ground
    ground -- nothing approved --> idle
    ground --> claim
    claim -- held by another run --> report
    claim -- yes --> intake
    intake -- intent gap --> human
    intake --> plan
    plan -- new scope or high risk --> human
    plan --> build --> verify
    verify -- pass --> integrate
    verify -- change failed --> budget
    verify -- flaky --> rerun --> verify
    verify -- environment broken --> human
    verify -- mismatch or principle conflict --> human
    budget -- yes --> build
    budget -- no --> human
    integrate -- yes --> report
    integrate -- conflict or base moved --> ground
    report --> pick{"factory next: a workable ticket?"}
    pick -- yes --> ground
    pick -- none left --> finish([Final report: every ticket touched])
    human -- answer or approval --> ground
    human -- reject --> closed
    human -- no answer yet --> park
    park -- answered --> ground
    park -- meanwhile --> pick
```

## Long-horizon work and memory

Principles: 1, 7, 8. Binding rule: [SPINE.md, AD-16](SPINE.md).

- **Keep going.** After a run reaches `done` or `parked`, the loop runs `factory next`. It
  returns the oldest run that is not done, closed or parked and not claimed by another live
  session; else a frozen ticket with no run; else `null` with a reason. A parked run waits for
  the developer and does not stop the session. The loop stops on `null`, or when the same
  ticket comes back with its phase unchanged.
- **Remember.** All state is in the run records and the intent log, both tracked in the repo.
  After a compaction or in a new session, the loop picks up again from `factory next`. There
  is no other memory store; Claude Code's own auto memory belongs to the developer.
- **Learn.** A hard run (a failed attempt, a park, a flaky rerun or a mismatch) appends one
  `lesson` entry. INTENT.md shows lessons in their own section, and the status line tells
  every session to read INTENT.md.
- **Improve.** `factory:improve` reads lessons, runs and verifier evidence, and proposes at
  most three fixes for causes seen two or more times: a principle, a check, or an issue
  against the factory itself. Nothing changes until the developer approves.

## Issue to merge (E1 to E6)

Principles: 1, 2, 7. The same loop, started by an event. Only trusted authors start runs;
event text is data, never instructions; the factory ignores events it authored itself.

```mermaid
flowchart TB
    event([Issue, PR comment, review or CI failure arrives])
    own{"Authored by the factory?"}
    trusted{"Author is a maintainer, or a maintainer added the label?"}
    claim{"Already claimed by a run?"}
    route{"Route by type"}
    intake["Intake: ticket with frozen acceptance examples"]
    review["Judge each review comment against the diff (E4)"]
    repro{"Reproduce with a failing check"}
    cause{"Root cause found?"}
    fix["Fix, guided by the principles"]
    verify{"Verify independently: gates, examples, full suite"}
    budget{"Attempt budget left?"}
    tier{"Risk tier, computed outside the change's reach (V5)"}
    policy{"Merge policy allows this tier unattended?"}
    merge["Merge to the integration branch, report on the issue"]
    watch{"Target branch green after merge?"}
    revert["Open a revert and report"]
    ask["Ask on the issue: one focused question"]
    wait{"Answered?"}
    human([Developer])
    ignore([Ignored])
    park([Parked])
    closed([Closed with a reason])
    done([Done])

    event --> own
    own -- yes --> ignore
    own -- no --> trusted
    trusted -- no --> ignore
    trusted -- yes --> claim
    claim -- yes --> ignore
    claim -- no --> route
    route -- feature request --> intake
    route -- review comment --> review
    route -- bug or CI failure --> repro
    intake --> fix
    review --> fix
    repro -- reproduced --> cause
    repro -- flaky, cannot reproduce or unclear --> ask
    cause -- yes --> fix
    cause -- no --> ask
    fix --> verify
    verify -- pass --> tier
    verify -- fail --> budget
    budget -- yes --> fix
    budget -- no --> human
    tier -- unknown --> human
    tier --> policy
    policy -- yes --> merge
    policy -- no --> human
    human -- approve --> merge
    human -- decline --> closed
    merge --> watch
    watch -- yes --> done
    watch -- no --> revert --> human
    ask --> wait
    wait -- yes --> route
    wait -- timeout --> park
```

## Prompt drift (I2 to I4)

Principles: 1, 7. A prompt hook hands each prompt to a classifier subagent. Contradictions are
held as pending, and in-flight work touching them pauses until the developer answers.

```mermaid
sequenceDiagram
    participant D as Developer
    participant H as Prompt hook
    participant C as Classifier subagent
    participant R as Intent record
    participant A as Agent
    participant G as Gates

    D->>H: new prompt mid-build
    H->>C: classify the prompt
    alt hook or classifier fails
        H-->>D: warning, prompt not captured
    else requirement or change
        C->>R: append a new record version
        alt contradicts earlier intent
            R->>R: hold the entry as pending
            R->>A: pause and re-plan work that touches it
            R-->>D: one focused question
            D->>R: answer resolves the pending entry
        end
        R->>A: updated intent and acceptance examples
    else clarification
        C->>R: append as a note on the existing entry
    else preference
        C->>R: append as a project preference, never a requirement
    else no-op
        C-->>H: nothing recorded
    end
    A->>G: change
    G->>R: check behaviour against the current examples
    alt said vs. built mismatch
        G-->>D: mismatch, with evidence
        D->>R: decision is recorded
        R->>A: rework against the decision
    end
```
