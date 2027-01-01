---
name: unslop
description: >-
  Finds code slop in a diff or a path and removes it without changing behaviour:
  dead code, duplicate helpers, one-caller abstractions, error-hiding try/except,
  comments that restate code, needless wrappers and off-pattern names. Use when the
  director says "unslop", "deslop", "clean up this diff", "remove the slop", "remove
  AI slop", "tidy this before review" or "strip dead code and unused imports". Not for
  scoring a whole tree (use factory-design:smell-audit) or restructuring a bloated
  design (use factory-design:refactor).
---

# Unslop

Slop is code that adds lines and no value. You find it, list it, and remove what you can
remove without changing behaviour. Anything that would change behaviour is reported, not
applied.

## Steps in order

1. **Scope.** Take the diff or path the director named. With none, use the current
   branch's diff against its base (`git diff <base>...HEAD` plus uncommitted changes).
   Read the touched modules in full, not only the hunks, so you know the owners and the
   naming already there. In a factory project, read the active entries from `factory intent show`.
   For standalone use without the kernel, read `.factory/intent/INTENT.md` if present.
2. **Find.** Check each kind in `references/slop-kinds.md`. Confirm every finding with a
   search for callers (`grep` for the name across the repo, including tests and entry
   points) before you call it dead or one-caller.
3. **List.** Write the findings first, before any edit. Read `references/list-format.md`
   for the format and for how to sort each finding into `safe` or `behaviour`.
4. **Find the tests.** Run the project's existing test command once before editing. If
   it is red before you start, stop and report that; you cannot prove behaviour is kept.
5. **Apply safe fixes in small steps.** One kind or one file per step. Run the tests
   after each step. If a step turns a test red, undo that step, move the finding to
   `behaviour`, and go on.
6. **Report.** The findings list with each item marked applied, reported or skipped, the
   test command and its last result, and the deeper smells you routed.

## Rules

- Behaviour stays put. A change that alters a return value, a raised error, a log line
  other code or people rely on, a public name or a CLI flag is `behaviour`: report it with
  the fix you would make, do not apply it.
- Do not edit tests to make a step pass. A test that pins a private helper is a finding,
  not a licence.
- Remove; do not replace. Unslop never adds a new helper, layer, flag or config.
- Keep comments that state an invariant, a reason or a link. Remove comments that say
  what the next line does.
- Stay in scope. Code outside the diff or path is only read, to find owners and callers.
- Route deeper problems instead of fixing them here: a long method, large module,
  shotgun surgery or repeated switch goes to `factory-design:smell-audit` or
  `factory-design:refactor`; a pattern question goes to `factory-design:pattern-judgment`.
  Name the route in the report.
- Leave factory state alone. Unslop changes source files only.
