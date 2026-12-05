# Part 7: Evidence, gaps, roadmap and references

[Index](README.md)

## 18. The theory against the five HARD-51 losses

| Task | What happened | Covered by | Verdict |
|---|---|---|---|
| flipt-3d5a | A cold Go build ran 31 min in the background; the session ended with nothing verified; it timed out | A5, M2 (fuel), §7.4 (warm environment) | Covered only partly. A5 turns "ended unverified" into "escalated". The external 3000 s limit was environmental, and only §7.4 fixes that. |
| flipt-cd18 | Stopped in verify; the verifier was in the background | A5, T3 | Covered |
| protonmail-5f07 | Stopped in verify | A5, T3 | Covered |
| protonmail-c5a2 | The loop never started; a quick untested fix | Routing; A1 needs a gate on every change | Not covered by the proofs as scored. The bench scores the working tree, so A1 cannot hold there. A routing and performance failure. |
| ansible-de5858 | Own examples passed; 9 hidden tests (interface names) missing | A6 (the examples were not independent); capture | A capture failure. The proofs do not prevent it; only H-capture measures it. |
| flipt (examples) | Accept and reject ran the identical command | A4 | Covered |

**Would escalation (§9.3) have caught ansible-de5858?** No. The hidden tests expected function names the task did not state. X1 fires only if the agent sees the names as a decision point, and in SWE-bench Pro there is no one to ask; X2 would have required examples from a separate context, which would not know the names either. Only a pinned external contract, or a question about the public interface answered by someone who knows it, prevents this class. E2 pins the contract for that reason (§15.2).

Forensic details: [HANDOFF.md](../../../handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md) and [evidence.md](../../../handoff/2026-12-03-swe-pro-postmortem/evidence.md).

## 19. Current factory against the theory (confirmed in code)

- The intent types are principle, spec, decision, preference, note and lesson (factory intent append --help). There is no assumption or feature type.
- factory freeze checks only accept-/reject- file names and hashes (tickets.py:82-89, 157). It does not run the examples on base, so A4 is not enforced.
- hooks.json has only the PreToolUse guard and SessionStart. There is no Stop hook (A5) and no PostToolUse hook.
- The intent id is max+1 (intent.py:82-84), so parallel branches collide (M5).
- The phase machine has 10 phases, constraining the path (runs.py:23-35). There is a verify attempt budget (fuel).
- Verify is an LLM subagent, not a kernel command. The tier is computed on an empty diff.
- There is no feature map, no verification harness artifact (A7), and no certificate.
- There are no escalation records, no authority events (A8) and no question inbox. Unattended mode skips principle approval, which is where intent enters.

## 20. Roadmap: build order derived from the theory

This ordering replaces Phase 1 and Phase 2 of the handoff plan. Each step names the assumption or theorem it makes true, and how it is checked.

| Step | Build | Makes true | Checked by |
|---|---|---|---|
| 1 | Collision-free ledger ids; ledger types assumption, feature, escalation, authority | M5, T12, A8 | pytest property tests (E0) |
| 2 | factory freeze runs every example on the base commit and requires it to fail (witness) | A4, T2 | pytest |
| 3 | Blocking factory verify with timeouts that writes the verdict; the LLM reviewer becomes advisory | A2, A1 locally | pytest |
| 4 | Stop hook that blocks while a run is non-terminal or background tasks exist; fuel ends in escalated | A5, M2, T3 | TLA+ (E0); runner check that Stop fires in -p |
| 5 | Evidence machine replaces the 10-phase machine; factory begin and seal; delete the one-command prose | M3, M4; cost | pytest; E5 |
| 6 | Verification harness generator with launch, doctor, drive, observe, isolate, teardown; visual capture; "first ticket builds verification" rule | A7, §7.4, §7.5 | E3 |
| 7 | Feature map bootstrap and coverage rebuild; differential out-of-scope oracle | T11, T8, §11 | E3 seeded regressions |
| 8 | Escalation triggers X1–X8, question inbox, ask rule, certificate, autonomy levels | §8, §9, T13 | E1, E2 |
| 9 | Lenses that emit fitness functions or reproduced findings | §10 | E4 |

Experiments follow the build: E0 with steps 1–5, E3 with steps 6–7, E1 after step 8, E2 last, E5 after step 5 and again at the end.

## 21. The concept

- Japan's software factories pursued reuse and standardisation (Cusumano 1991).
- Code is the design and the build is manufacturing (Reeves 1992). With LLMs, design labour is cheap; intent and evidence are scarce. The factory is quality control, not an assembly line.

Toyota Production System mapping:

| TPS term | Factory equivalent |
|---|---|
| Muda (waste) | Ceremony |
| Jidoka (stop the line on a defect) | The gate stops the line |
| Poka-yoke (mistake-proofing) | The enforcement ladder |
| Pull / just-in-time | Loading and the next ticket |
| Andon (signal for help) | The one question |
| Kaizen (continuous improvement) | Lessons → checks |

## 22. References

Checked by the 2026-12-03 web pass unless marked.

- Alpern and Schneider 1985, Defining liveness.
- Schneider 2000, Enforceable security policies.
- Hoare 1969, An axiomatic basis for computer programming.
- Harel 1987, Statecharts.
- Shapiro et al. 2011, CRDTs; INRIA RR-7506 (G-Set, 2P-Set).
- Schuurmans 2023, arXiv 2301.04589.
- DeMillo, Lipton and Sayward 1978, mutation testing.
- Khuller, Moss and Naor 1999, budgeted maximum coverage.
- Rothermel and Harrold 1997, safe regression test selection.
- Golovin and Krause 2011, adaptive submodularity (arXiv 1003.3967v5).
- Necula 1997, proof-carrying code.
- Ford, Parsons and Kua 2017, Building Evolutionary Architectures.
- ISO/IEC 25010:2023.
- Hevner et al. 2004, design science.
- Cusumano 1991; Reeves 1992.
- Barr et al. 2015, the oracle problem (recalled, unverified).
- Feathers 2004, characterisation tests (recalled, unverified).
- Little 1961; Hanley and Lippman-Hand 1983; Sheridan and Verplank 1978; Parasuraman, Sheridan and Wickens 2000 (all recalled, unverified).
- arXiv, full text: 2502.13069 (Ambig-SWE), 2405.15793 (SWE-agent), 2410.14684 (RepoGraph).
- arXiv, abstract only: 2602.11988, 2601.20404, 2607.27250, 2608.17177, 2607.22585, 2609.40303, 2610.01769, 2603.26233, 2607.22898, 2609.16936, 2503.09089, 2602.02084.
- pstack: skills/create-verification-skill, create-formal-verification-skill, interrogate, correct (cursor/plugins repository).
