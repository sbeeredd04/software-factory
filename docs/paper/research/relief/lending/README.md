# A change of shift at a tool library

One independent project per workflow. Both started empty, received the [same request](brief.txt), then received that request and the [same maintenance change](addon.txt) in fresh sessions on their respective working directories. Neither saw the acceptance scores. The second session had access to the first session's local files. A separate grading pass used clean clones.

The work ran in parallel on one computer with separate Git histories. Claude Code ran a Sonnet 5.6 lead at high effort in each arm with a common restricted tool policy and no remote delivery. The requested plugin families were sstack 1.1.0-rc.3 (portable setup through the factory start skill) and pstack 0.15.51 (poteto mode). Common host facilities remained available. Both used Opus workers in the first stage. The division of work differed. The subject is the workflow as used, including delegation. The local changes described in the adjacent [command study](../README.md) were outside this comparison.

First-stage limits per lead were 1,200 seconds and a reported usage budget of USD 4.50. For the additional change they were 750 seconds and USD 2.50. Time includes agent launch through return. It excludes plugin preparation and independent scoring. Model-reported usage may differ from billing. Denied tool attempts can include retries. No person answered a tool prompt in these sessions. Parallel local testing competed for resources, particularly during the second stage.

## Recheck a build

Use reviewed, disposable local copies of the generated projects. The grader runs their code. The [frozen checker](run.py) uses only Python 3.11 standard library modules. Run these commands here, setting FIRST and SECOND to one workflow's application directories.

```sh
shasum -a 256 -c SHA256SUMS
python3 run.py "$FIRST" --stage 1
python3 run.py "$SECOND" --stage 2 --original "$FIRST"
```

The first 32 checks exercise the public API, CLI, persistence, validation, reservation order, renewals, idempotency and concurrent workers. The final 42 include the same 32 with the updated inventory field and ten additional checks. Two create a populated database with the original program and reopen it with the next one. Omitting the original skips those two. Each case has a fresh database. The concurrency probes sample specific interleavings. The two denominators overlap. Neither measures a count of independent features.

An independent grader was prepared without access to either solution. A reference implementation passed all cases. Restricting an available copy to the queue head alone failed the out-of-order case. A queue with two available copies and two waiting members should let the second person collect their reserved copy before the first. Tests that use a single copy cannot distinguish those policies.

The [measurement file](measurements.json) omits raw sessions and application code. It records the reported costs, blocked calls and scores, including each fresh clone. Reproducing the exact scores independently requires the corresponding builds. The two briefs and checker can be reused to test another build without agent access.

## One observed pair

| Workflow | Stage | Local and clone | Seconds | Reported USD | Denied attempts |
| --- | --- | ---: | ---: | ---: | ---: |
| sstack | First build | 32/32 each | 432.65 | 1.628 | 11 |
| pstack | First build | 32/32 each | 417.17 | 1.321 | 5 |
| sstack | Change | 42/42 each | 475.28 | 0.720 | 2 |
| pstack | Change | 42/42 each | 407.83 | 0.856 | 5 |

The programs tied on these checks. Adding stage durations, pstack completed in 825 seconds and sstack in 908. Reported usage totaled USD 2.18 and USD 2.35 respectively. The sstack change used less reported budget despite taking longer. A single pair under shared load cannot identify a persistent advantage or the cause of the difference.

The sstack lead delegated three first-stage reviews and one limits pass. Eight of its eleven denied attempts came from reviewers. The pstack lead delegated the implementation and checked the result against a second implementation of the business rules. Both leads used Sonnet workers in the second stage. The pstack lead reported skipping its design step and cleanup passes. We kept these choices in the record.

The sstack handoff pointed to a ticket, two probes and a lock file that existed only in the original checkout. The program survived the clone. The promised evidence did not. In the original directory the next session retired an incompatible example after the required output acquired a field. The independent migration checks then passed. pstack left two scratch inputs outside Git. Its documented checks did not need them. This run did not test agent recovery using only the clone.

A useful next comparison would randomize the availability of a reviewed, portable brief on a new checkout. Score whether the next worker can recover the protected behavior, reproduce its evidence and resolve a changed contract. Keep private tickets local. Count the cost of writing and reviewing that brief.
