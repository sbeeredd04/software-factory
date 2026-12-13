# Factory v2 research: questions and method

Research date: 2026-11-27. Status: research complete; see [SYNTHESIS.md](SYNTHESIS.md).
Project positions going into design: [POSITIONS.md](POSITIONS.md).
Understanding comes before design; no v2 design decisions are made here.

## Framing

The factory's moat is agents shipping code reliably and fast while humans design, think,
set product direction and improve the workflow agents ship through. The factory is a
skill/harness layer on top of Claude Code. External improvement (the factory itself) comes
first; internal improvement (per-codebase adaptation) comes later. The core must make future
change cheap.

Two layers: this directory is the ideation layer (research, then design). Implementation
starts later on a fresh, near-empty branch built from that design. v1 modules are not
carried forward by default; one is reused only when the design calls for it. Findings should
therefore describe what the core needs, not which v1 parts to keep.

## Hypotheses

- **H1 - Pattern propagation.** Frontier agents imitate the patterns they find in a codebase.
  Bad code begets bad code, so slop compounds. Principles documents and comment bans are
  patches, not a core design.
- **H2 - Intent alignment.** The largest gap is verifying that what a developer means in
  natural language matches the runtime semantics of the code. Drift between intent, spec and
  behavior produces bad code and eventually bad software.

## Research questions

- **RQ1 - Platform.** What does Claude Code provide out of the box, and how does it work
  (agent loop, context, tools, subagents, skills, hooks, plugins, memory, MCP, SDK,
  headless/CI)? What should the factory build on rather than rebuild?
- **RQ2 - Practice.** How do the best practitioners ship with agents (Claude Code team,
  Anthropic engineering, named practitioners)? Which practices are evidenced, not asserted?
- **RQ3 - Pattern propagation (H1).** What evidence exists that agents copy surrounding code
  quality? What mechanisms keep a codebase improving rather than degrading under agents?
- **RQ4 - Intent alignment (H2).** How can intent be captured, formalized and checked against
  behavior? Keep apart: proofs and model checking; contracts, types and property tests;
  spec-driven development; evals and acceptance tests.
- **RQ5 - Human role.** What needs a human, when does a human come in, how do they stay
  informed, how does design keep up, how does a human keep up with shipped code, what happens
  when the developer no longer knows what is being built, and where is the line of not needing
  to know everything?
- **RQ6 - Self-improvement.** What is known about agents evaluating themselves, improving their
  own workflow (skills, prompts, harness) and adapting dynamically, and where does it fail?

## Method

- Parallel research streams, one per source cluster, each writing notes to `sources/`.
- A source counts only if its page was actually fetched and read; search snippets do not count.
- Notes are paraphrase plus at most one short quote per source; no page dumps.
- Each stream ends with agreement, conflict, open questions and design implications.
- Synthesis per question goes in `SYNTHESIS.md` once all streams return.

Prior work: `../factory-product.md` covers Factory (factory.com) Missions and is not repeated.
