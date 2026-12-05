# Part 5: Judgment, shipping, the feature map and the harness

[Index](README.md)

## 10. Judgment, lenses, fallacies; shipping

**Domains.** ISO/IEC 25010:2023 has nine characteristics: functional suitability, performance efficiency, compatibility, interaction capability, reliability, security, maintainability, flexibility, safety. The 2011 edition had eight. Architecture shows up as structure.

**Checkable parts** become fitness functions (Ford, Parsons and Kua 2017) and go into the gate. That admission is capture: A4 and A6 apply.

**Judgment parts** go through a single lens mechanism:

    (domain, trigger over F and the diff, questions, recipe for turning findings into fitness functions)

- Lenses load on demand.
- A lens output is one of:
  - a witnessed fitness function;
  - a finding with a reproducing run (pstack skills/interrogate/SKILL.md);
  - nothing.
- Findings with no run are dropped.

**Fallacy → guard:**

| Fallacy | Guard |
|---|---|
| Affirming the consequent | Witness, mutation score |
| Circular reasoning | A6 |
| Hasty generalisation | Property tests, held-out examples |
| Argument from ignorance | Coverage-derived F |
| Post hoc | Reproduce first |
| Moving the goalposts | Frozen oracles |
| Appeal to stale authority | T9 |
| False dilemma | Prototypes |
| Composition | Gate on the merged state |
| Equivocation | F's vocabulary |
| Survivorship | Intention-to-treat |
| Texas sharpshooter | Pre-registration |
| Sunk cost | Fuel |
| Confirmation bias | Adversaries must prove findings by a run |

**Proof-carrying PR** (by analogy with Necula 1997). Each PR's certificate holds:
- oracles by kind, with witnesses;
- mutation score;
- verification coverage, with unverified features named;
- intent deltas;
- recorded assumptions with blast radius;
- F impact;
- screenshots;
- lens findings with reproductions.

Review cost is then proportional to assumptions plus intent deltas, not to the size of the diff.

**Bottlenecks.**
- Questions: assume and record, batch, park one ticket and never the pipeline.
- CI: T8, parallel runs, tiers.
- Flakes: quarantine.
- Merge conflicts: small stacked PRs, and tickets scheduled on disjoint F regions. That affects throughput only, by T6.
- Environment: §7.4.

## 11. The feature map

**Bootstrap on an existing repo:**
1. Derive candidate features mechanically from entry points: routes, CLI subcommands, pages and screens, public API symbols, scheduled jobs.
2. Run the existing suite with coverage to get code ↔ test edges.
3. The developer approves the feature list once.
4. Features with no tests get characterisation tests (snapshot oracle) as their first obligation.

**Maintenance.** The map is **an output of verification**. Every gate run with coverage recomputes code ↔ obligation edges, so those edges cannot drift. Only the feature list and the obligation tags are written by hand.

**Invariants** checked by factory drift:
- paths exist;
- every feature has a runnable obligation;
- every non-infrastructure region maps to a feature;
- no doc describes a feature that has no code.

**Uses:**
- the T11 partition;
- impact and blast radius;
- the loader key (T7);
- detecting reuse when an ask duplicates an existing feature;
- the scope of elicitation.

**Open problems:**
- Coverage tooling per language.
- Repos with weak suites, where the map starts mostly as snapshots.
- Non-code behaviour such as config and infrastructure.

**Evidence.** Code graphs reliably improve localisation, with modest end-to-end gains:
- RepoGraph +2.0 to +2.7 points (2410.14684);
- RepoAtlas +2.4 points (2609.16936 (abstract));
- LocAgent (2503.09089 (abstract));
- RPG-Encoder (2602.02084 (abstract)).

No study measures traceability maps used inside an agent loop. That use is a hypothesis.

## 12. Harness mapping and measured cost

| Need | Mechanism (Claude Code docs) |
|---|---|
| On-demand slices | .claude/rules/*.md with paths frontmatter, generated per feature from F; Cursor globs and Codex nested AGENTS.md (32 KiB cap) are equivalents |
| Prompt-time slice | UserPromptSubmit additionalContext, capped at 10,000 characters |
| Fast feedback | PostToolUse checks after edits (SWE-agent: removing the edit linter dropped 18.0% → 15.0%, 2405.15793) |
| Turn control (A5) | Stop hook with decision:block, cap 8; CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1 |
| Independence (A6) | Subagents start with fresh context and return only their report |
| Small listing | Skill listing budget 1% of the window; descriptions capped at 1,536 characters |
| Compaction | Root CLAUDE.md and skill bodies (5k tokens per skill, 25k total) are re-injected; path rules are lost until a matching file is touched; so state lives on disk |
| Cost | stream-json total_cost_usd; --max-budget-usd |

**Measured in HARD-51** (bench/swe-pro/results/hard51/trials.jsonl; 47 baseline and 45 factory trials that recorded turns and tokens; two factory timeouts recorded neither). The handoff quotes 52.5 factory turns, and an earlier draft 51.4; both used other trial subsets. The figures below are recomputed from trials.jsonl and supersede them.

| | Baseline | Factory | Ratio |
|---|---|---|---|
| Mean turns | 9.5 | 53.7 | 5.7× |
| Median input tokens per turn | 26.8k | 33.5k | +25% |
| Mean input tokens | 305k | 1.96M | 6.4× |

The burn is mostly the number of turns, with a smaller per-turn context increase. Budgets must therefore cap calls per state transition, not only bytes loaded.

## 13. Architecture in three layers

| Layer | Components | Judged by |
|---|---|---|
| Guarantee (proved under assumptions; T3 pending a model check) | Ledger as an event log, the evidence machine, the gate, witnesses, hooks plus server CI, the verification harness | T1–T4, T10–T13 |
| Information / capture (measured) | Elicitor, escalation triggers X1–X8, principles, F, assumptions, admission of fitness functions, external planning docs as checked views of the ledger | H-capture, H-silent, H-assume, H-escalate |
| Performance (free to optimise, by T6) | Loader, scheduler, fuel, advisory lenses, prompts, model | Cost, throughput |

External planning docs: BMad's PRD, architecture and stories are treated as views of the ledger, checked by traceability ids.
