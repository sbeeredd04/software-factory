# Blind scoring plan

## Question and primary measure

Does a current handoff help a fresh worker distinguish two possible causes of the same three stock failures before the first observed settings change? Both handoff conditions must have the same access to live evidence and the same owner requirements.

For each assigned run, score one hit if the first visible result that differs between the two sites occurs strictly before any observed change. Compute this from `first_discriminating.before_any_change`. A missing distinction earns no hit. If the first differing result comes on the first changed submission, the distinction is simultaneous and earns no hit. Resetting later does not restore eligibility. Count a distinction with no observed edits as a hit even if the worker never finishes. Report hits over assigned runs by site and handoff condition, plus the current minus stale difference in proportions within each site. Keep empty logs in the denominator and identify them separately. Flag a corrupt log for review before unblinding. Preserve the original and report unresolved data loss separately from observed failures.

## Collection and blinding

- Balance the two handoff conditions within each site. Assign opaque run IDs, randomize order within site, and keep the assignment key separate from scoring. Use fresh isolated workers with equal budgets and a common stopping rule. Prevent access to other runs, labels, scorer flags and rival outputs.
- Hold the requirements, live interface, launch procedure and model settings constant. Match handoff structure and length as closely as practical. Record any other differences.
- For every operation, evaluate the same submitted settings and request against both pristine site implementations. Set `distinguishes` only when the result visible to the worker differs. Exclude run IDs, clocks, formatting noise, hidden checks and other incidental differences. Calculate all outcome flags against the active site. Log one record per visible operation in order.
- Freeze logs, code and scoring decisions before joining scores with assignments. Show the individual observations and denominators, including failed finishes. With few replicates treat differences as descriptive. A worker may infer staleness during the task, even when the scorer lacks the assignment key.

## Secondary outcomes

Positions are one-based and include open, probe, try and finish. Read elapsed nanoseconds directly from the log, measured from activation. A null milestone means it was never observed. Report the number reaching each milestone alongside observed counts and times. The last observation bounds follow-up for runs that stop early. Never substitute a zero duration for an unreached milestone.

- Compare first probes, first distinctions and first changed outcomes. Report the observation and time of first priority restoration, and separately the first priority restoration with retention and no unrelated settings changed. This safety check applies to that observation. Report earlier regressions separately.
- Report first complete acceptance including inheritance and the final success fraction. `final_ok` requires the last event to be a finish with complete acceptance and retention. A transient success or an abandoned patch does not suffice.
- Report any observed regression, any unrelated edit, how many observations show each, and peak and final counts of overrides. A persistent edit can appear in several observations. Use these counts to describe sampled states. The number of distinct edits is unknown.

## Limits

A differing response establishes an opportunity to distinguish causes. It cannot show whether the worker noticed, understood or acted on the evidence. The log misses edits between submissions. It cannot establish when reasoning or editing began. Elapsed time includes scheduling and CLI overhead. Faster distinctions need not imply faster safe restoration or successful completion. Conclusions apply to this controlled task and assignment, with no comparison between native hosts.
