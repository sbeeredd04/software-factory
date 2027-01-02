---
name: help
description: >-
  Reads the project with factory diagnose, answers a plain ask about the factory or the repo,
  and routes it to the right factory skill; hands build work to factory:start word for word.
  Use when the director says "help", "factory help", "what can the factory do here", "where do
  I start", "is this repo ready", "check my setup" or "get me started". Not for building
  (use factory:start) or for an audit by name (use factory:audit).
allowed-tools: Bash(factory *), Read, Glob, Grep
---

# Help

## Steps

1. Run `factory diagnose` (read-only, runs no project command). Reuse its JSON all turn unless the director changes something.
2. Classify with `references/routes.md`: one ask, one route. Build plus question -> answer the question in one line, route the build.
3. Build, fix, change or ship code -> `factory:start` with the director's words unchanged; no summary, scope or plan.
4. `factory.installed` false, or "where do I start" -> `references/first-ten-minutes.md`.
5. Lead with the answer or route; cite the diagnose field or file:line behind each fact; name the next command or skill in one line.

## Running project commands

- A proof replaces the local recipe. To extend one, include the checks to keep. Explicit commands replace discovery for both tests and lint. When the scope is unclear, `factory profile plan` with the proposed flags shows which results would drop without running anything.
- Ask once for the whole proof, including fault trials, as in `references/first-ten-minutes.md` step 2. Leave recurring checks to setup.
- `unattended` true -> never prove; report the candidates as unproven and stop.
- Never record checks; send a proven recipe to `factory:setup`, which asks before `factory config set-checks`.

## Rules

- Never build, edit or apply anything; change state only through `factory` commands.
- Never print a value from settings, env or MCP config; key names only.
- Never narrow a risk class, protected path or permission; route it to the director with the facts.
- Unroutable ask -> one question that splits the two likeliest routes, not a menu.
