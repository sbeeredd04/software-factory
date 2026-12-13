# Foundations

The living summary of the research that Factory v2 was designed from, plus what the
SWE-bench Pro run changed. The notes themselves are archived, unchanged, at
[archive/research/factory-v2/](archive/research/factory-v2/). That tree is about 6,700
lines: ten source files, the synthesis, the questions and the project positions. This file
did not re-fetch those pages. A number below is the synthesis's paraphrase unless it is
cited to [RESULTS.md](RESULTS.md). Treat a paraphrase as unverified until someone checks
the archived note against the page.

Research date of the archive: 2026-11-27. Status of this file: summary, 2026-12-04.

## Positions that still bind

Recorded in the archive as OP1 to OP6. They are inputs, not findings.

1. **Intent is the core.** A spec captures intent once. Later prompts move it. When the
   developer says one thing and the agent builds another, something has to say which is
   the reference. Intent is tracked across the session, not only at the start.
2. **Principles are part of intent.** A project's principles are what it upholds when a
   decision is close. They are product and building rules, not code style. The factory
   supplies the mechanism. The project supplies the principles.
3. **Build on Claude Code.** Hooks, skills, subagents, plugins, headless mode. Portability
   is later, if ever.
4. **Prove it with a measured comparison.** Arms: Claude Code alone, Claude Code with the
   factory, and Claude Code with other stacks. Compare resolve rate, intent fidelity, cost
   and tokens. A single-shot issue benchmark can show "no worse at bounded cost". Intent
   needs a multi-turn suite with a simulated developer who changes requirements.
5. **Pull instructions when the step needs them.** Do not load everything up front. Claude
   Code already loads a skill body on invoke. Layout does most of this.
6. **The core comes first.** Modules come after. A v1 piece is reused only when the design
   asks for it.

## What the sources support

The archive's synthesis drew twelve requirements. Short form:

1. **Thin layer.** Use Claude Code's loop, permissions, skills, hooks, subagents and
   headless runs. Do not rebuild them. Preview features sit behind a small adapter.
2. **Intent before code.** A few acceptance examples a person reviews, sized to the
   change, including a case that must be rejected. That is the human's main lever. The
   largest measured loss in the notes is natural language to a checkable spec, not spec
   to proof.
3. **Checks frozen away from the implementer.** The agent that writes the change does not
   own the check. A conflict between the spec and the check escalates. It is not edited
   away.
4. **Enforcement is deterministic. Prose explains.** A rule that must always hold becomes
   a hook, a deny rule, a lint, a test or CI. A rules file stays a short map. The notes
   found prose rules ignored or rotting wherever a stream looked.
5. **Gate rules sit outside the change.** Review rules and evals are read from the base
   or from a protected file. The change under test cannot edit its own gate.
6. **Check strength is measured.** Mutation score, a diff that removes assertions, or a
   behaviour diff against a reference. A passing test under-determines behaviour. The
   notes cite divergence in about 30% of patches that passed a SWE-bench-style suite.
   That figure is a paraphrase in the archive, not re-checked here.
7. **A correction becomes a check.** Correction, then a rule, then a repeated rule, then
   a check that fails on the original mistake. Keep provenance, and a way to delete the
   check when it stops earning its cost.
8. **Entropy control is rationed.** Cleanup is standing work with a cap a person can
   review. A ratchet can gate new lines and let a legacy count only shrink.
9. **Human attention follows risk.** Tiers by blast radius, reversibility and whether a
   check exists. The person approves from evidence. A change to tests or gates is always
   surfaced.
10. **Durable artifacts, not chat memory.** Decisions, examples and lessons live in the
    repository. Auto memory is per machine and invisible to subagents. An informing
    artifact is a pointer. No study in the archive shows that an informing artifact
    improves defect detection.
11. **The factory changes itself only through an eval a person approves.** Build the eval
    from a real failure. Hold out trials. Re-run on a model upgrade. Roll back in one step.
12. **A harness trick should be removable.** Models improve. Keep the state, the roles and
    the gates. Replace the procedure.

Two hypotheses from the questions file:

- **Pattern propagation.** Unchecked agent authorship lines up with more complex code in
  the studies the archive trusts. The strong claim, that a frontier agent copies a bad
  example it can see, is shown on older models and is not settled for current ones. Agents
  also ignore diffuse local conventions and fall back on generic priors, so good code does
  not automatically beget good code. Deterministic lints whose message names the fix rank
  above principles prose.
- **Intent alignment.** Supported, and sharper than first stated. From a formal spec,
  generating code that checks is the easier half. Knowing the spec matches what the person
  meant is the open half. Same-model self-review does not count: the notes report judges
  preferring their own output. A finding survives when something runs.

The practice notes agree on a short recipe, with conflicts they do not resolve: isolate
the task, plan when intent is unclear, require a real run before "done", review in layers,
keep gate rules out of the change, turn corrections into checks, bound repair and then
escalate. Human review is required in some reports and sampled or skipped in others. Plans
are central in some and dismissed in others. Those conflicts are recorded in the archive.
They are not settled here.

pstack, in the practitioner notes, is a skill pack built around verification, small
commits, and turning a correction into a check. It had not been run against the factory
when the notes were written. It still has not. There is no evidence either way.

## What the SWE-Pro run changed

OP4 said a single-shot benchmark could show "no worse at bounded cost", and that intent
would need another suite. HARD-51 pass 1 is that kind of benchmark. The full table and
the limits are in [RESULTS.md](RESULTS.md). Short form, so this file does not become a
second results page:

- No pass-rate difference (paired test p = 1.000). Factory cost on valid trials was 3.6x
  the baseline. The factory arm had 4 agent timeouts. The baseline had 0.
- Pass 1 only, 47 of 51 tasks, 46 valid trials per arm, network open, not comparable with
  the official locked leaderboard.
- The baseline rate is possibly contaminated: 17 of 94 trials (7 baseline, 10 factory)
  were flagged by the network audit. The comparison holds. Do not quote the absolute
  baseline rate as a clean number.
- The loop ran in every valid factory trial, so the cost is not "the plugin did nothing".
  `FACTORY_UNATTENDED=1` removed the developer, which is where intent enters. The run
  measured ceremony on a single-shot task. It did not measure intent fidelity.

The five-task bench and the 10-task pilot are in the same index. They are different
protocols. Do not add them to the HARD-51 rate.

Plugin evals under `plugins/*/evals/` are written and have never been run. The archived
notes are not behavioural evidence either.

## Papers named after the archive

The post-mortem names these at abstract level only. This file did not read them. They are
not in the archived synthesis.

- Scaffolds change cost more than pass rate: 2607.22585, 2609.40303.
- Multi-turn suites where a plain agent drops: EvoCode-Bench 2605.24110, FeatureLoop
  2610.35488, SWE-Milestone 2603.13428, SWE-EVO 2512.18470, RepoReuse 2609.35357.
- Context files add cost without an average gain: 2602.11988.
- Keep a rule only when an A/B shows a gain: 2610.14216.
- A short agent map, CI checks that docs are fresh, and a doc-gardening agent: the
  OpenAI harness notes, as cited in the post-mortem.
- Spec-first test generation and bug detection: 2608.17177.

Use them as a reading list. Do not cite a point from this section as a measured result.

## What is still open

- Intent fidelity and drift across sessions. That is the B4 suite. It has not been built.
- Whether pstack, or a notes file, matches the factory on that suite.
- Whether frontier agents copy bad local examples. The archive leaves this unresolved.
- Whether any informing artifact improves human review. The archive found no study.
- The supported login and usage terms for headless runs, as an open tracker note. Runs
  have happened. The note is not closed.
- Install from the public marketplace, plugin evals, `claude plugin validate`, and
  whether a bare-shell deny still allows `bash scripts/...`.

## Archive map

| Path under `docs/archive/research/factory-v2/` | What it is |
| --- | --- |
| `POSITIONS.md` | OP1 to OP6, the project positions |
| `QUESTIONS.md` | H1, H2, RQ1 to RQ6, and the method |
| `SYNTHESIS.md` | The synthesis this file condenses |
| `sources/01-claude-code-platform.md` | Official platform notes |
| `sources/02-anthropic-engineering.md` | Engineering posts |
| `sources/03-claude-code-team-practice.md` | Team practice reports |
| `sources/04-practitioners.md` | Practitioners, including pstack |
| `sources/05-intent-alignment-verification.md` | Intent and verification |
| `sources/06-code-quality-pattern-propagation.md` | Code quality and copying |
| `sources/07-human-role-comprehension.md` | The human role |
| `sources/08-self-improvement.md` | Self-improvement and cheating checks |
| `sources/09-intent-drift-bmad.md` | Drift and BMad |
| `sources/10-benchmarking.md` | Benchmark options |

Each source entry has a URL, a date, an evidence type and a paraphrase. Cite an entry as
the archive does: `[05#15]` means entry 15 in `sources/05-*.md`.

## How to use this file

Cite this file for a claim about what the factory is for. Cite the archive for a number,
a URL or a disagreement. Do not copy the archive back into `docs/research/`. A doc that
grows past its line budget, or that names a path that is not there, is a drift finding,
not a silent rewrite.
