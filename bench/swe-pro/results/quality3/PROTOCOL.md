# quality3: baseline vs factory vs pstack on HARD-51 (pre-registered)

Fixed before any scored trial of this run. A pilot for the owner's question "how well does
each stack perform and execute reliably, judged on the quality of its output". It is
separate from the D12 showcase and E1 protocols and does not change OR-8.

## What is compared

Three arms on the same 51 real pull requests (HARD-51), through the harness in this folder.
They share Claude Code 2.1.332, `claude-sonnet-5-5`, `bypassPermissions`, disabled web
tools, the factory's Stop hook and the environment preparation.

- `baseline`: the task instruction as given.
- `factory`: `factory` and `factory-design` from the committed tree (`git archive HEAD`),
  `factory setup` run, prompt prefixed `/factory:start `.
- `pstack`: pstack 0.15.51 from cursor/plugins at
  `eae858f3b0c8f6feb1cc2b37095d13133261fc58` (`harness/pstack/claude-code`), installed at
  project scope, prompt prefixed `/pstack:poteto-mode ` (its README's entry for rigorous
  work; the Claude Code docs say a leading user-invoked skill runs under `-p`). Every pstack
  role is set to `inherit-parent`, so its subagents run the session model like the other arms.

Known handicaps, recorded, not corrected: pstack's `/deslop` step comes from
`cursor-team-kit`, which Claude Code does not have; its Cursor-only steps (Bugbot,
Automations, cloud agents) are skipped by its own adapter; its multi-model panels collapse to
one model. The factory under test is the lean kernel on `dev`: the control, the criteria
interview and the intent proposals are not built.

## Outcomes

Primary, deterministic, no model judge:

1. **Resolved**: the trial's patch, applied to a fresh task image, passes the task's own
   hidden tests (`regrade.py`). This is the correctness half of quality.
2. **Clean resolved**: resolved, and the patch is not bloated (non-test lines changed at most
   3x the gold patch's), adds no debug output and adds no TODO/FIXME/XXX/HACK marker
   (`quality.py`).

Reliability is reported as k of 3 per task and arm: a task is "reliably resolved" by an arm
when all three passes resolve it.

Secondary, reported, never decisive: median lines changed and size against gold, trials
touching non-test files the gold patch does not touch, comment ratio, debug and marker
counts (resolved trials only); a blinded review (`blind.py` packets, rubric fixed in that
file, letters assigned by hash, key kept from the reviewer), by a model or a person, scored
after the deterministic results are written; cost, tokens, turns and wall time.

## Validity

A trial is valid when Harbor's error policy gives it a reward, it called no model family
larger than the session model (no Opus or Fable), and for `factory` and `pstack` the plugin
is installed (`plugin list`) and loaded (the init event). Whether the entry command took
effect is reported per arm (factory: kernel or intake/loop call; pstack: a Read of a pstack
file) and analysed intention-to-treat. Invalid trials are counted, not dropped.

## Analysis

Per arm: rate with a Wilson 95% interval for both primaries. Per pair of arms (baseline vs
factory, baseline vs pstack, factory vs pstack): exact McNemar on (task, pass) pairs and an
exact task-level sign test. Three comparisons are made, so a p-value is read against
0.05/3 = 0.0167. With about 150 pairs per comparison and the HARD-51 discordance rate (9 of
45), a gap smaller than about 10 points will not show; "not shown" is a likely outcome and
is reported as such.

## Procedure

Three passes, `quality3-r1`, `quality3-r2`, `quality3-r3`, each one trial per arm per
task. Arm order rotates by task index within a pass. All three passes run whatever pass 1
shows. Results: `summarize.py quality3-r1 quality3-r2 quality3-r3 --out quality3`, then
`blind.py` on the same runs.
