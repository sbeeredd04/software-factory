# H19 amendment 2: H19b saturation check

Committed before any H19b trial. The specs are in `bench/mini/build2/` (clinicq, warrantly, tallyclub), and
the runner support is 271bde8.

- **Check.** Baseline only, 3 trials per spec, `claude-sonnet-5-5`, `--open-bash`,
  `--max-budget-usd 10` per session, `--timeout 3600` per session.
- **Rule (carried over from AMENDMENT-1 and scaled to the larger specs).** A spec is usable for H19b only if baseline's
  mean final-session features passed is at most 70% of that spec's features. The rule looks at
  baseline only, so it cannot favour an arm.
- **If no spec is usable,** the multi-session design at this size is also saturated. That is recorded as a
  finding: on stdlib-sized products, current models keep earlier features working without help. The next step is then a larger
  repo or a real-repo task series, pre-registered separately.
- **Also recorded:** per-session regressions, false claims and built-but-unclaimed features. These are
  descriptive only and do not decide which specs are usable.
