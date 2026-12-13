# Factory v2: project positions

Recorded 2026-11-27. These are the project's stated positions going into design. They are
inputs, not findings: where the research ([SYNTHESIS.md](SYNTHESIS.md)) agrees, disagrees or
has little evidence, that is noted.

## OP1 - Intent is the core

Alignment with, and understanding of, the developer's intent is the most important thing the
factory does. Little published data on it does not make it less important.

The drift mechanism:

- A spec captures intent at definition time.
- During implementation the developer keeps prompting. Each prompt shifts intent a little, and
  nobody specs every prompt.
- Agent and developer drift apart. When the developer says one thing and the agent builds
  another, there is a mismatch and no artifact that says which one is correct.

So intent has to be tracked across the whole session, not only captured once. Formal
verification and verification against ground truth both matter, and both need intent as the
reference.

Research fit: H2 is supported and the gap sits at natural language to spec (SYNTHESIS RQ4).
Evidence on drift across many prompts is thin; stream 09 covers it.

## OP2 - Principles are part of intent

Each project has principles: what it upholds and which decisions matter when it changes. They
are product and building principles, not code-style rules, and they are part of intent
itself. Intent is not only "what to build now" but also "what this project stands for", and
both have to be captured, kept current and checked. Any concrete principle in these notes is
an example only; the factory supplies the mechanism, each project supplies its own
principles.

## OP3 - Optimize heavily for Claude Code

Build on Claude Code primitives (hooks, skills, subagents, plugins, headless mode, Code
Review) rather than staying tool-neutral. Portability comes later, if ever.

## OP4 - Prove it with a benchmark A/B

The highest-leverage proof is a public benchmark run in an isolated environment with several
arms: Claude Code out of the box, Claude Code with the factory, and Claude Code with other
stacks (pstack, superpowers, BMad, spec-kit and similar). Compare resolve rate, intent
fidelity, cost and tokens. The aim is the best stack for shipping reliably.

Constraints and caveats:

- The repository rule forbids running the `claude` CLI here, so the benchmark runs in a
  separate isolated environment (container or cloud runner), only with explicit approval.
- Single-shot issue benchmarks (SWE-bench style) do not exercise intent drift across many
  prompts. A public benchmark can show "no worse at bounded cost"; showing the intent value
  probably needs a small multi-turn suite with a simulated developer who changes
  requirements. Stream 10 covers options.

## OP5 - Instructions pulled on demand

Skills, markdown docs, hooks and prompts add up to heavy context. Instead of loading all of
it, the agent pulls the instructions it needs, when it needs them, based on what is running.
The goal is the right context at the right moment, from a graph of instructions, without
building an orchestration engine. This is worth exploring alongside the core and may become
part of it, but the core comes first.

Platform fit, to verify against current docs: Claude Code already loads skill bodies only
when a skill is invoked, and hooks can add context at events such as a user prompt or a tool
call. On-demand instructions may be mostly a matter of how the factory lays out its content.

## OP6 - Start with the core

Design and build the core first and find the best way to develop it. Implementation starts
on a fresh, near-empty branch once the design is agreed (see [QUESTIONS.md](QUESTIONS.md)).
