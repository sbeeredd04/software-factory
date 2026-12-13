# Results index

Each recorded comparison of Claude Code alone (baseline) with Claude Code plus the factory.
The limits sit next to the numbers. A rate without its limits is not a result this file stands
behind.

Raw job transcripts for the SWE-Pro runs are git-ignored (`bench/swe-pro/jobs/`, about 283 MB)
and exist only on the original machine. The five-task rows are git-ignored under
`bench/results/`. What is committed is named in each entry.

Plugin evals under `plugins/*/evals/` are written and have never been run. The plugin tree
is about 200 Markdown files and about 4,500 lines. Those files have no behavioural result of
their own. The runs below are the behavioural evidence.

## HARD-51 pass 1

Source: [`bench/swe-pro/results/hard51/summary.md`](../bench/swe-pro/results/hard51/summary.md)
and `trials.jsonl`, generated from `hard51-r1`. Claude Code 2.1.332 and `claude-sonnet-5-5`
in both arms (the pins in [`factory-v2/VERSIONS.md`](factory-v2/VERSIONS.md)). One harness
commit (`f97465df5aca`).

| | baseline | factory |
| --- | --- | --- |
| Resolved / valid | 38/46 (82.6%, Wilson 95% CI 69.3–90.9) | 36/46 (78.3%, CI 64.4–87.7) |
| Cost, valid trials | $7.84 | $28.19 (3.6x) |
| Mean turns | 9.5 | 52.5 |
| Agent timeouts | 0 | 4 |

Paired valid tasks: 45. Baseline only: 5. Factory only: 4. Exact McNemar p = 1.000. Task-level
sign test p = 1.000 (factory higher on 4 tasks, baseline higher on 5). The factory loop ran
in 46/46 valid factory trials.

Limits, all of them apply to the table above:

- Pass 1 only. Passes 2 and 3 never ran. The protocol said all three passes run whatever
  pass 1 shows. That did not happen.
- 47 of 51 tasks ran. 46 valid trials per arm. Baseline lost `vuls-5af1a2` to
  `VerifierTimeoutError`. Factory lost `qutebrowser-3e21c8` to `CancelledError`.
- The agent network was open in both arms. Harbor's egress lock needs the kernel option
  `CONFIG_NFT_FIB_INET`, which the host lacked. Web tools were disabled. This run is not
  comparable with the official locked leaderboard. See
  [`bench/swe-pro/README.md`](../bench/swe-pro/README.md), Deviations.
- The baseline figure is possibly contaminated: 17 of 94 trials (7 baseline, 10 factory)
  were flagged by the network audit. A flag is a pattern match, not proof that a trial
  fetched a fix. The comparison holds: dropping the flagged trials leaves 31/39 and 28/36,
  and the paired test stays non-significant. Do not quote the absolute 82.6% baseline as a
  clean number.
- In-place grading agrees with the fresh regrade on 46/46 baseline trials and 28/46 factory
  trials.
- `FACTORY_UNATTENDED=1` was set in both arms. The factory arm parks on a question instead
  of waiting for a developer. The run measured the unattended loop.
- Pre-registration of three passes is broken. Raw jobs are not in the repository.

`POSITIONS.md` already said a single-shot benchmark of this kind could show "no worse at
bounded cost", and that intent would need a multi-turn suite. That note is
[`archive/research/factory-v2/POSITIONS.md`](archive/research/factory-v2/POSITIONS.md) (OP4). The cost ratio
here is 3.6x. There is no pass-rate difference on this run.

The Phase 1 exit run (15 tasks, lean factory, cost at most 2x, zero factory timeouts)
has not been started. The command is in
[`docs/design/phase-1-lean-factory.md`](design/phase-1-lean-factory.md).

The 9 tasks where the arms disagreed are the five baseline-only tasks (`ansible-de5858`,
`flipt-3d5a34`, `flipt-cd18e5`, `webclients-5f0745`, `webclients-c5a208`) and the four
factory-only tasks (`ansible-d33bed`, `element-web-66d0b3`, `vuls-e1fab8`,
`webclients-e65cc5`). Short ids; the full instance ids are in `trials.jsonl`.

## SWE-Pro pilot

Source: [`bench/swe-pro/results/pilot/summary.md`](../bench/swe-pro/results/pilot/summary.md).
Same pins, same open network, same permission mode (`bypassPermissions`), one trial per arm.

| | baseline | factory |
| --- | --- | --- |
| Resolved / valid | 9/10 | 9/10 |
| Cost | $0.85 | $4.29 |
| Mean turns | 6.7 | 42.9 |

Limits: 10 tasks, one trial each, not a confidence result. Network audit flagged 0 trials.
Not leaderboard-comparable, for the same deviations as HARD-51. The loop ran in 9/10 valid
factory trials. In-place grading agrees 10/10 baseline and 7/10 factory.

## Five-task bench

Source of the totals: the post-mortem record, not a committed jsonl. The harness writes
`bench/results/`, which git ignores. Both arms resolved 5/5. Cost was $0.17 baseline and
$2.35 factory. Mean turns were about 5 and about 17. Tokens were not recorded in that note.

Limits: five tiny tasks, one trial each, directional only. Permission mode was `dontAsk`,
not the SWE-Pro mode. That trial ran the earlier toy-image pin, not the version both pins
now hold (see the history of [`factory-v2/VERSIONS.md`](factory-v2/VERSIONS.md)). No
network-audit row exists for this run. Do not put these totals next to HARD-51 as if they
were the same protocol.
