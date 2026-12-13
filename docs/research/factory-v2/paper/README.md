# Reliable autonomous building with intent: a working paper

Status: working paper, 2026-12-03. Combines the theory draft, the SWE-bench Pro post-mortem, the round-table rulings and the evaluation proposals. Citations were checked by a web pass on 2026-12-03 unless marked (recalled, unverified) or (abstract). Nothing here has been run as an experiment yet except HARD-51.

## Abstract

The factory's goal is accuracy to intent: a codebase that agents build and ship by themselves, with no rework needed from the developer, at bounded cost. We model it as a control system around an LLM agent. Errors fall into three classes: capture (intent never reached the record), enforcement (code that breaks the record shipped) and persistence (something that held was later lost). Verification is the precondition for controlling the last two.

The thesis has three parts:
1. **Constrain states, not paths.** Every guarantee is a safety property enforced by a monitor over durable states. Execution monitors can enforce exactly this class, so the agent is restricted no more than the guarantees require.
2. **Every obligation has an independent, witnessed, runnable oracle.** No regression is checked against the old code on everything out of scope; conformance is checked against examples from an independent source on everything in scope (the partition theorem).
3. **The human supplies information and authority only, at points the kernel can detect.** Once the gate holds, the only defects that can ship lie in in-scope oracles, assumptions, corpus gaps or unmapped behaviour (residual-risk theorem). That fixes where the human belongs: before freeze, at escalations, and at the certificate, never inside the build loop.

HARD-51 (SWE-bench Pro) showed the current factory at no better pass rate for 3.6× the cost, mostly from ceremony and unfinished turns. Two experiments test the thesis directly: Ambig-SWE for capture and escalation, and a 30-PR todo++ build for autonomous building, drift and human placement.

## Contributions

- A formal model with assumptions A1–A8 and theorems T1–T13 (Parts 1–2).
- Verification as the foundation: oracle kinds, the partition theorem, environment as an artifact, verifying the verifier (Part 3).
- A capture theory (when to ask, good and bad assumptions) and a human-in-the-loop design: escalation triggers X1–X8, non-blocking escalation, graduated autonomy (Part 4).
- One lens mechanism for design, architecture, quality domains and fallacies; the proof-carrying PR; the feature map (Part 5).
- Pre-registered hypotheses, two primary experiments and kill criteria (Part 6).
- The theory checked against the HARD-51 losses and the current code, and a build order (Part 7).

## Status of claims

| Status | Claims |
|---|---|
| Proved, under the named assumptions | T1, T2, T9, T11, T12, T13 |
| Argument sketch only | T4, T6 |
| Cited result applied here | T7 (Khuller, Moss and Naor), T8 (Rothermel and Harrold), T10 (Schneider) |
| Pending a model check (E0) | T3; that the kernel triggers in §9.3 are never skipped |
| Design obligation, measured | P5 (via H-silent) |
| Hypotheses (Part 6) | H0, H-verify, H-capture, H-assume, H-silent, H-drift, H-rework, H-partition, H-featuremap, H-lens, H-cost, H-escalate, H-place, H-review, H-autonomy |
| Measured | HARD-51 results and cost (§12, §18) |

## Parts

| File | Sections |
|---|---|
| [01-model.md](01-model.md) | §1 Problem; §2 Error classes; §3 Design filter; §4 Formal model and assumptions |
| [02-kernel.md](02-kernel.md) | §5 Kernel as a monitor; §6 Theorems |
| [03-verification.md](03-verification.md) | §7 Verification |
| [04-capture-and-human.md](04-capture-and-human.md) | §8 Capture; §9 Human in the loop |
| [05-judgment-and-shipping.md](05-judgment-and-shipping.md) | §10 Lenses, fallacies, certificate; §11 Feature map; §12 Harness and cost; §13 Three layers |
| [06-evaluation.md](06-evaluation.md) | §14 Hypotheses; §15 Experiments (E1 Ambig-SWE, E2 todo++); §16 Kill criteria; §17 Threats |
| [07-evidence-and-roadmap.md](07-evidence-and-roadmap.md) | §18 HARD-51 losses; §19 Current gaps; §20 Roadmap; §21 Concept; §22 References |

Related: [post-mortem handoff](../../../handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md), [project positions](../../../archive/research/factory-v2/POSITIONS.md).
