---
name: design
description: >-
  Routes software-design work to the right skill in this module: smell audit,
  refactoring moves, pattern judgment or slop cleanup. Use when the director asks
  about dirty code, clean code, code smells, refactoring, technical debt, design
  patterns or a design report card, or names Refactoring.Guru, Fowler or the Gang of
  Four, and the job is not yet clear. Not for a job that already names one skill;
  load that skill directly.
allowed-tools: Read, Grep, Glob
---

# Software design palette

Original playbook. Names and URLs point at [Refactoring.Guru](https://refactoring.guru/refactoring), Fowler's *Refactoring*, and the Gang of Four. Do not paste their prose into a review or a skill.

## Which skill

| Job | Skill |
|---|---|
| Score a tree against the 23 smells | `factory-design:smell-audit` |
| Choose a technique and a safe order of moves | `factory-design:refactor` |
| Decide whether a pattern belongs | `factory-design:pattern-judgment` |
| Remove slop from a diff or a path, keeping behaviour | `factory-design:unslop` |

Load one. Do not load them all unless the director asked for a full report card. A report card uses the audit first, then one technique per failing smell, then a pattern check that mostly says "do not add this."

## What this palette is for

Refactoring changes structure and keeps behaviour. A smell is a sign, not a verdict that a pattern must be installed. Technical debt is Ward Cunningham's loan: speed borrowed now, paid as slower change later. The interest on this kind of debt is shotgun edits and divergent modules, not a missing diagram.

## Rules that outrank the catalog

- In a factory project, use the active entries from the caller's `factory intent show`.
  For standalone use without the kernel, read `.factory/intent/INTENT.md` if present.
  Recorded intent outranks this palette.
- A smaller diff that hides the symptom fails. Fix the class of problem in the module that already owns it.
- No second path, no flag whose only job is to hide a smell, no helper with one caller "for now."
- Separate a refactor from a feature. Tests stay green after each move.
- In a procedural codebase, "class" means the module. Extract a module before inventing a hierarchy.
- A pattern is the end of a refactor when duplication or a repeated switch is already there. It is speculative generality when it arrives first.
- Strategy, Command, and Factory are often a function in Python. A class per case is the criticism page's hammer.
- Use the project's existing logging and error paths. Do not add a second format.

## Sources

Read [../../references/sources.md](../../references/sources.md) when you need the book or the page. Read [../../references/smell-technique-map.md](../../references/smell-technique-map.md) when a smell already has a score.
