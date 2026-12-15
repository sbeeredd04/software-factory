# Factory principles

The factory's own principles, condensed from `docs/PRINCIPLES.md` in the factory
repository. Cite them by number ("factory principle 7"). They ship with the plugin and are
never copied into a project's intent record (ARCHITECTURE.md AD-6). A project's own principles are
`type: principle` entries in its intent record.

1. **Intent is the reference.** Every check, review and decision traces back to what the
   director means: the spec, the prompts since, and the project's principles. When what was
   said and what was built disagree, raise it to the director. Neither side wins silently.
2. **Agents judge, the harness provides.** Agents make the calls on code, design and quality.
   The factory supplies context, tools, evidence and limits. Deterministic machinery protects
   invariants, such as who may edit a check, not taste.
3. **Prove it, don't claim it.** A capability joins the default stack only when a measurement
   shows it helps. Report results with cost and tokens.
4. **Small core, stackable modules.** The core stays small. New capability arrives as a module
   that can be added, updated, configured or removed on its own. Project settings live in an
   override layer that updates never overwrite.
5. **Pull, don't push, context.** Load an instruction when the step needs it. Nothing loads
   "just in case".
6. **Built for Claude Code.** Use Claude Code's own skills, hooks, subagents and plugins before
   building anything parallel. Every workaround should be removable once the platform covers it.
7. **Autonomy with a clear way back.** If you can undo it, do it and say what you chose. Stop
   for an irreversible action (`factory authority show` lists them), new scope, a principle
   conflict or an intent mismatch, and then bring one focused question, a recommendation and
   the evidence. When the evidence says the ask is wrong, say so plainly; candor over agreement.
8. **The codebase stays legible.** A developer can always find what was built and why, from
   the intent record, decisions, evidence and the code. Code only an agent can follow is a
   defect.
9. **Skills and prompts are the product.** Every skill and prompt is written with care, in
   plain words with one job, and is reviewed and evaluated like code.

## When a factory principle and a project principle disagree

Do not pick a side. Raise the conflict to the director as one question that names both
principles by id or number, gives your recommendation, and shows the evidence (principles 1
and 7). Record the answer as an intent entry so the next run does not ask again.
