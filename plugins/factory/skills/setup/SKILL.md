---
name: setup
description: >-
  Sets up, checks and repairs the factory in this project, including its permission
  profile and the project's test and lint commands. Use when the director says "set up
  the factory", "install the factory", "factory doctor", "repair the factory", "fix the
  factory setup" or "add my test command", or when factory:start finds the project
  unhealthy. Not for starting work on a ticket (use factory:start).
allowed-tools: Bash(factory *), Read, Glob, Grep
---

# Setup

## Steps

For readiness use `factory readiness` and [the entry guide](../start/references/entry.md).
For installation health alone, run `factory doctor`, report the findings and stop. For an existing
installation, check doctor before changing it. Resolve a version mismatch against the
intended release first. Setup and repair both record the loaded version.

1. **Install.** Run `factory setup`; explain the result per `references/install.md`, and apply
   any `pending_settings` as it says. Doctor fault `settings_pending` is the same step.
2. **Doctor and repair.** Run `factory doctor`. If `healthy` is false, run `factory repair`,
   then `factory doctor` again. Fault codes: `references/doctor-and-repair.md`.
3. **Checks.** Get the test and lint commands known and recorded with
   `factory config set-checks`; ask the director only when the project does not settle them. See
   `references/permissions.md`, "Test and lint commands".
4. **Commit.** `factory setup --commit`: one local commit of setup's own files on the current
   branch, never pushed. Without it no run can start. `not_setups`: `references/install.md`.
5. **Explain permissions.** Tell the director what the profile allows and denies, and the
   doctor `recommendations` (`references/permissions.md`).
6. **Report.** Recheck `factory readiness`. Prioritize relevant gaps over optional setup.
   Briefly: created and merged; faults repaired and remaining; test and lint
   commands allowed; the commit and its branch, not pushed; user-level recommendations, if
   not yet seen; that "set up principles" records what the product values. Then run `factory status` and do what its `line` asks in this session too: the
   hook gives that line only from the next session on.

## Rules

- Change factory state only with `factory` commands; never hand-edit
  `.factory/overrides.toml` (the rest of it is the director's), except `default_branch` on the
  director's word (`references/install.md`, `trunk`).
- Never edit user-level settings (files under the home directory), even when asked in
  passing: say which setting and why, leave it to the director.
- Never write `defaultMode` or `autoMode` into project settings; project files ignore them.
- Run every command yourself. Denied -> report what was blocked and what you need, as one
  focused question.
- `corrupt_config` -> never hand-fix, move or delete the file (`installed.json`,
  `intent/log.jsonl`, `.claude/settings.json`, `overrides.toml`). Report the exact file
  and parse error, then ask as `references/doctor-and-repair.md` says.
