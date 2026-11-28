---
name: setup
description: >-
  Sets up, checks and repairs the factory in this project, including its permission
  profile and the project's test and lint commands. Use when the developer says "set up
  the factory", "install the factory", "factory doctor", "repair the factory", "fix the
  factory setup" or "add my test command", or when factory:start finds the project
  unhealthy. Not for starting work on a ticket (use factory:start).
allowed-tools: Bash(factory *), Read, Glob, Grep
---

# Setup

You make this project ready for the factory and explain what changed (R2, R3, R15). You
finish with a report. You do not start work on tickets; `factory:start` does that.

## Steps

1. **Install.** Run `factory setup`. Read `references/install.md` to explain what it
   created and merged.
2. **Doctor and repair.** Run `factory doctor`. If `healthy` is false, run
   `factory repair`, then `factory doctor` again. Read `references/doctor-and-repair.md`
   for what each fault code means and what to do when one remains.
3. **Checks.** Make sure the project's test and lint commands are known, so the factory
   can run them without a prompt, and record them with `factory config set-checks`. Read
   `references/permissions.md`, section "Test and lint commands". Ask the developer once
   at most.
4. **Explain permissions.** Read `references/permissions.md` and tell the developer what
   the profile allows and denies, and the doctor `recommendations` for user-level settings.
5. **Report.** Give a short report:
   - what was created and merged;
   - faults repaired and faults remaining;
   - the test and lint commands now allowed;
   - the user-level recommendations, if the developer has not seen them.

## Rules

- Run one command per Bash call, with no `;`, `&&` or `|`, and read files with Read, never
  `cat`. A compound call runs only when every part is allowed (code.claude.com/docs/en/permissions).
- Change factory state only with `factory` commands. Record test and lint commands with
  `factory config set-checks`; never hand-edit `.factory/overrides.toml`. The rest of that
  file belongs to the developer.
- Never edit user-level settings, such as files under the home directory. Explain the
  recommendation and leave the choice to the developer.
- Never write `defaultMode` or `autoMode` into project settings. Project files ignore them.
- Run every command yourself. If one is denied, report what was blocked and what you need,
  as one focused question.
- A corrupt file (`corrupt_config`) is never hand-fixed or deleted: not `installed.json`,
  not `intent/log.jsonl`, not `.claude/settings.json`, not `overrides.toml`. The guard
  denies writes to kernel-owned files, and `factory repair` does not rewrite corrupt files.
  Report the exact file and parse error, then ask one question as
  `references/doctor-and-repair.md` says.
