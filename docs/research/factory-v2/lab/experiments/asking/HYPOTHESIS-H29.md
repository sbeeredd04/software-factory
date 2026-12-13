# H29: do the vague-ask fixes hold on tasks nobody tuned against?

Committed before the run. Status: pre-registered.

## Why

H26 to H28 diagnosed and scored every fix on the same six tasks (bench/mini/vague). A fix that only fits
those six is noise. bench/mini/vague2 is six new tasks, written blind (see its README).

## Arms (all attended, claude-sonnet-5-5, Claude Code 2.1.332, 3 trials, L0 L1 L2, $3 cap per trial)

- `factory`: PR #16 head (example-rejection fix 2771331; principles asked before the task).
- `factory-deferred`: the same plus exp/h28-defer-principles 3b14fe8 (principles named once in the report).
- `baseline`: Claude Code with no plugin.

The three run at the same time, three containers each.

## Predictions

Numbers are counts over 6 tasks x 3 trials (36 trials at L0+L1, 18 at L2).

1. Deferred factory, L0+L1 passes >= baseline - 3. (H28 on the old set: 17 against 19-20.)
2. Principles questions: factory >= 27/54 (H26c showed 45/54) and deferred <= 3/54.
3. Kernel stalls (run ends in a phase other than done, read from factory_phases and the final message)
   <= 5/54 for each factory arm. (Old set: 3/54 to 4/54.)
4. L2: deferred passes >= baseline - 1, and cost per pass <= 2.5x baseline. (Old set: 2.2x.)
5. Share of ask-only requirements recovered at L0+L1, deferred >= baseline - 5 points.

## Reading

- 1 and 3 hold: the fixes generalise; deferring principles is ready to propose for adoption.
- 1 or 3 fails: the old-set gains were fitted to those tasks; diagnose the new failures before any fix.
- 2 fails for the deferred arm: the skill change does not do what it says.
- With n = 3 per cell, a result within one pass of a bar is reported as at the bar, not as a win or loss.
