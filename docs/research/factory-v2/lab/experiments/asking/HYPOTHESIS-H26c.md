# H26c: the factory asks when it is not told to run unattended

Pre-registered 2026-12-11, before any H26c run. Follows RESULTS-H26b.md.

## Theory

In H21 and H26b the factory ran with `FACTORY_UNATTENDED=1`, and its skills say an unattended run never
waits for an answer. A person using it at the keyboard runs attended. Attended, the factory should ask
about real gaps, like baseline does with the ask sentence. Attended mode also turns on the principles
capture (one question about project principles when none exist), which costs a question that matches no
requirement.

## Run

The fixed factory (2771331 plugin; bench with `--attended`), vague set L0, L1 and L2, 3 trials each,
54 trials. Comparison: the same-day baselines from H26b (L0+L1) and H26 (L2), same harness.

## Predictions

1. A share at L0+L1 at least 68% (H26b factory 61.8%, baseline 72.5%). Falsified below 68%.
2. Task passes at L0+L1 at least 17 of 36 (H26b factory 12, baseline 20). Falsified below 17.
3. At L2, at most 3 of 18 trials ask a question that matches no requirement, not counting a single
   principles-capture question. Falsified above 3.
4. Reported, not predicted: cost per pass against baseline, and how many trials spend a question on
   principles capture.

## Not claimed

If it holds, the factory's asking deficit was a bench setting, not the design. It still would not show
the factory asks better than baseline.
