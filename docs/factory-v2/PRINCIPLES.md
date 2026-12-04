# Factory v2 principles

What Software Factory v2 upholds, and which decisions matter when it changes. These are
product and building principles, not code style. Every design and every module cites the
principles it serves. "Source" lines cite the owner positions OP1-OP6 in
[POSITIONS.md](../archive/research/factory-v2/POSITIONS.md). The living summary is
[../FOUNDATIONS.md](../FOUNDATIONS.md). Status: draft, awaiting owner approval.

## 1. Intent is the reference

Every check, review and decision traces back to what the developer means: the spec, the
prompts since, and the project's principles. When what was said and what was built disagree,
the factory raises it to the developer. Neither side wins silently.

Source: OP1, OP2.

## 2. Agents judge, the harness provides

Agents make the judgment calls on code, design and quality. The factory supplies context,
tools, evidence and limits around them. Deterministic machinery protects invariants (who may
edit a check, what reaches a protected branch), not taste.

## 3. Prove it, don't claim it

A capability joins the default stack when a measurement shows it helps: the benchmark, the
multi-turn intent suite, or a real failure turned into an eval. "Seems useful" is not enough.
Results are reported with cost and tokens.

Source: OP4.

## 4. Small core, stackable modules

The core stays small and changes rarely. New capability arrives as a module that can be
added, updated, configured or removed on its own. A project's own settings sit in an override
layer that updates never overwrite.

Source: OP6.

## 5. Pull, don't push, context

Agents load the instructions they need when they need them. Nothing is loaded "just in case";
every always-on line has to earn its place.

Source: OP5.

## 6. Built for Claude Code

Use Claude Code's own primitives (skills, hooks, subagents, plugins, mods, headless runs)
before building anything parallel to them. Every factory workaround should be removable once
the platform covers it.

Source: OP3.

## 7. Autonomy with a clear way back

The factory works unattended within the scope the developer approved and comes back only
when it must: new scope, a principle conflict, an intent mismatch, or real risk. When it
comes back it brings one focused question, a recommendation and the evidence.

## 8. The codebase stays legible

Developers can always find out what was built and why, from durable artifacts: the intent
record, decisions, evidence and the code itself. Code that only an agent can follow counts as
a defect.

## 9. Skills and prompts are the product

Every skill, prompt and setup file the factory ships is written with care: plain words, one
job, nothing a reader has to decode. They are reviewed and evaluated like code, because a
sloppy instruction produces sloppy work at scale.
