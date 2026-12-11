# Proposal: verification and audit skills (review of pstack and Pocock)

Date: 2026-12-10. Sources: cursor/plugins pstack 0.15.51 (no pstack commits since 2026-12-04), mattpocock/skills 5da0a43 plus 23 later commits. Research notes: `v2.0-plan/research/pstack.md`, `v2.0-plan/research/pocock.md`. This idea is already in the plan as FM-SE-11 ("environment manifest and verification recipe, proven end to end before use", spec-only) and as A7 Runnable in `paper/01-model.md:77`. This note links it to the lab evidence and pre-registers a test.

## Principle

- **Reusable work becomes a skill.** If many people or runs need the same work without being asked, such as building a verification recipe, it ships as a skill. It must not depend on someone writing the right prompt.
- **One-off audits are skills too.** A setup audit that runs once per project and reports what to fix still ships as a skill, so every project gets the same checklist.

## Evidence that the gap is real

- In the HARD-51 and H10 trials, the bench harness chose `checks.test` with a per-language rule (`bench/swe-pro/arms.py:44-47`). Nothing proved the command ran:
  - openlibrary (Python) got `npm test`, because a package.json exists.
  - protonmail's root package.json has no test script.
  - protonmail `packages/shared` uses karma, not jest.
  - vuls (LNUBvTK) could not resolve go.sum entries offline.
- The factory's setup skill records whatever command it is given. Its `allowed-tools` is `Bash(factory *)`, so it cannot run the command to prove it.
- H13 found base-side problems that a proven recipe would have listed up front: a PYTHONPATH leak, a submodule (infogami), a generated package.json, relative workspace symlinks.

## pstack create- and maintain-verification-skill

| pstack element | Factory today | Adopt? |
|---|---|---|
| Interview the repo, not the user | setup asks the developer once | **Adopt**: detect from repo facts, ask only when unsure |
| Fix a checkout that does not build first | not done | **Adopt** as the audit skill's first finding |
| Launch, Doctor, Drive, Evidence, Cleanup, Helpers | `factory doctor` checks factory files, not the project | **Adopt**: Doctor and aimed per-package runner first; Drive later |
| Prove the generated skill end to end once; unexecuted is a draft | never proven | **Adopt**: core of H16 |
| Feature map, 3 to 5 user journeys | criteria and frozen examples | **Defer**: link journeys to criteria ids later |
| Maintain: clean, changed or blocked; edits only its own dir | none | **Adopt later** as `factory:improve` input |
| Daily cadence | guide advice only | **Skip**: nothing schedules it in pstack either |

## Pocock deltas since 5da0a43

| Change | Adopt? |
|---|---|
| grilling: done means every fact is looked up; stop asking while sub-agents explore | **Adopt** in intake: questions only for facts the repo cannot answer |
| implement-spec: delegate all hands-on work, including debugging | **Skip** for now: untested against our time budget |
| handoff: date the document, warn claims may be stale | **Adopt** for run handoffs and lessons |
| disableBundledSkills for harness name collisions | **Note** in INSTALL: `factory:loop` and `factory:setup` can collide with built-ins |
| ask-matt on-ramps; domain-modeling ADR revert | **Skip**: no factory analogue |

## Proposed skills (owner decision, not built)

1. **factory:verification** (reusable). Writes `.factory/verify/recipe.md` plus commands:
   - per-package runner (jest from the nearest config, karma, mocha, pytest, go);
   - one read-only doctor;
   - base-side caveats (PYTHONPATH, submodules, generated files, symlinks).
   It proves the recipe once by running the doctor and one existing test per runner on the untouched checkout, then records the commands with `factory config set-checks`.
2. **factory:audit** (one-off). Read-only report on a project's setup:
   - checks recorded but unproven;
   - test script missing;
   - runner mismatch;
   - H13 base-environment hazards;
   - permission gaps.
   It edits nothing.

**Owner questions:**
- Proving needs the skill to run project commands, which is wider than `Bash(factory *)`. Options: a new `factory checks prove` subcommand (kernel) or a wider permission profile.
- Where generated artifacts live: `.factory/verify/` or project skills. This is a SPINE question.

Cross-reference: H12 (`judge-reachability.md`) already proposes the aimed jest command and pytest over npm. H16 tests only "generate, then prove once".

## H16

Pre-registered in `experiments/verification-recipe/HYPOTHESIS.md`.
