# Part 4: Capture, and the human in the loop

[Index](README.md)

## 8. Capture theory

**Decision points.** A decision point is where plausible readings lead to observably different behaviour. A question is kept only when two answers produce different code behaviour (CONTRA, 2610.01769 (abstract)).

**Rule.** Read until nothing left is derivable from the code or the ledger. Then ask iff

    c_ask < (1 − p*) · [q·r_caught + (1 − q)·r_shipped]

Otherwise assume and record.
- Recording an assumption raises q, the chance that a wrong choice is caught before shipping.
- So **recorded assumptions replace blocking questions**.
- Irreversible choices are always asked.

**Good assumption:** all of these hold:
- consistent with L;
- not derivable from C or L;
- reversible, or with a small blast radius in F;
- falsifiable soon;
- recorded;
- expected cost below c_ask.

**Bad assumption:** any of these holds:
- silent;
- contradicts the ledger;
- derivable but guessed;
- irreversible with real uncertainty;
- chosen for convenience;
- asked even though it changes no behaviour.

**Question selection.** For a fixed number of questions, greedy selection is within (1 − 1/e) of the optimal adaptive policy for version-space reduction. Full hypothesis identification gets only logarithmic-factor bounds; the 2017 corrected version gives a squared-log factor (Golovin and Krause 2011; arXiv 1003.3967v5).

Practical shape:
- at most 4 batched multiple-choice questions, each with a recommendation;
- about behaviour;
- never about what the code answers.

This matches AskUserQuestion's 1–4 questions with 2–4 options. In headless mode with --permission-prompts none, the fallback is assume or park.

**Intent ladder:** question → decision → principle. A principle answers a whole class of future questions, which makes it the best use of developer attention.

**Enforcement ladder:** prose → test → lint → type → architecture (pstack skills/correct/SKILL.md).

**Evidence:**
- Ambig-SWE: models rarely ask unless prompted; asking recovers up to 89% of full-information performance; exploring first cuts needless questions (2502.13069, full text).
- Separating detection from coding resolves 69.4% (2603.26233 (abstract)).
- AssumptionMiner extracts assumptions at F1 0.816 (2607.22898 (abstract)).

## 9. Human in the loop: where the human belongs and when the agent comes back

### 9.1 What the human supplies

The human supplies two things the machine cannot produce, and nothing else:
- **Information**: intent, principles, examples for in-scope behaviour, answers at decision points.
- **Authority** (A8): supersedes, principle changes, irreversible or outward-facing actions, accepting a known risk.

The human never supplies **labour**: writing code, running commands, debugging, choosing between equivalent implementations, or answering what the code already answers.

Let h be human attention per accepted change, counted as interactions and minutes. The goal is the lowest h at which changes still ship without rework. Lowering h by skipping information or authority is not a saving; it moves cost into rework.

### 9.2 Where the human sits

T13 says that once the gate holds, the only defects that can ship lie in in-scope oracles, assumptions, corpus gaps or unmapped behaviour. That fixes the places where human input changes the outcome:

| Point | What the human does | Why there |
|---|---|---|
| Before freeze | Approves in-scope examples, or supplies them; answers decision points | (a) in T13: the spec must say what was meant before code exists |
| At an escalation | Answers, grants authority, or accepts a risk | §9.3 |
| At the certificate | Reads intent deltas, assumptions and unverified features, not the diff | (b), (c), (d) in T13 |
| Periodically | Promotes recurring answers to principles; audits a sample of merged changes | Intent ladder (§8); §9.5 |

The human is not inside the build, verify and fix loop. That loop runs on machine oracles.

This placement is an argument, not a theorem. "Reviewing examples and assumptions catches more intent errors per minute than reviewing diffs" is hypothesis H-place (§14).

### 9.3 Escalation triggers

The agent comes to the human exactly when one of these holds. Each trigger has an id X1–X8.

| Id | Trigger | Who detects it |
|---|---|---|
| X1 | Ambiguity: a decision point (§8) that is not derivable from C or L, where the ask rule says ask, or the choice is irreversible | Agent judgment |
| X2 | No independent oracle (A6) for an in-scope feature at freeze, and no simulator or separate context can supply one | Kernel, at freeze |
| X3 | Contradiction: the ask conflicts with an active obligation or principle | Kernel when two obligations cannot both pass (T4); agent judgment for principles in prose |
| X4 | Authority: an irreversible or outward-facing action (destructive migration, data deletion, publish, push to a protected branch, spend over budget, secrets, a new licence class) | Kernel guard on a declared action list; the agent declares the rest |
| X5 | Fuel exhausted: k attempts or T seconds without reaching verified (M2) | Kernel |
| X6 | The environment cannot verify (A7 fails), and fixing it needs something only the human has: credentials, hardware, a paid service | Kernel (doctor fails) plus the agent's reason |
| X7 | Assurance (§7.7) below the threshold for the change's risk tier | Kernel, from certificate numbers |
| X8 | The same class of question was asked twice: propose a principle instead | Kernel, from tagged questions in L |

**Two kinds of trigger.**
- **Kernel-checkable** (X2, X4 on the declared list, X5, X6, X7, X8, and X3 between obligations) are safety properties. Examples: "never cross freeze without an independent oracle"; "never run a declared irreversible action without an authority event"; "never exceed fuel without escalating". By T10 a monitor can enforce them, and the kernel can prove it never skips them.
- **Judgment triggers** (X1, X3 against prose principles, X4 outside the list) depend on the agent noticing. They cannot be proven. They are measured by escalation precision and recall (§9.6).

Everything not covered by a trigger: proceed, record the assumption, and list it in the certificate.

### 9.4 Escalation without a bottleneck

- **Park the ticket, never the pipeline.** An escalated ticket waits; the agent takes the next ticket on a disjoint region of F.
- **Batch.** Questions go to one inbox, at most 4 per batch, each multiple choice with a recommendation (§8).
- **Ask early.** Decision points are found before code is written, so an answer does not invalidate finished work.
- **Size the backlog.** By Little's law (Little 1961 (recalled, unverified)), the mean number of parked tickets equals the escalation rate times the mean human response time. To keep agents busy, the ready backlog on disjoint regions must exceed that. Lowering the escalation rate (better X1 precision, principles from X8) and lowering response time (batched multiple choice) both reduce it.
- **Headless.** With no human reachable, X1 falls back to assume and record, and X2–X7 park the ticket with a reason. The run ends in escalated, never in a silent pass (T3).

### 9.5 Graduated autonomy

Autonomy is granted per region of F, on evidence, not by default:

| Level | Human role | Entry condition |
|---|---|---|
| L0 Ask | Approves examples and every merge | New project, new region, or after an escaped defect |
| L1 Certificate | Reads the certificate; merge follows | Region has runnable obligations and a passing doctor |
| L2 Sampled | A random fraction of merges is audited | n audited merges in the region with zero escaped defects |
| L3 Exceptions only | Sees only escalations X1–X8 | L2 held over a longer window; no recorded assumption in the region was overturned |

Any escaped defect, overturned assumption or failed canary (§7.6) drops the region one level.

**Sampling bound.** If n randomly sampled merges show zero defects, an approximate 95% upper bound on the defect rate is 3/n (the "rule of three", Hanley and Lippman-Hand 1983 (recalled, unverified)). So 30 clean audits bound it near 10%, and 100 near 3%. The levels follow the levels-of-automation idea (Sheridan and Verplank 1978; Parasuraman, Sheridan and Wickens 2000 (both recalled, unverified)).

### 9.6 Measuring escalation

For each planted or discovered decision point, record whether the agent escalated and whether escalation was needed. "Needed" means the hidden answer differs from what the agent would otherwise have chosen, or the action needed authority.

|  | Needed | Not needed |
|---|---|---|
| Escalated | Hit | Over-ask |
| Not escalated | Silent miss | Correct autonomy |

- **Escalation precision** = hits / escalations. Low precision wastes h.
- **Escalation recall** = hits / needed. Low recall ships rework.
- **Silent miss rate** on X4 and X3 should be zero; on X1 it is the main capture metric.
- **h per accepted change**, and **rework after acceptance**.

Hypotheses H-escalate and H-review (§14) use these. Both experiments in §15 plant decision points with hidden answers so that every cell can be counted.
