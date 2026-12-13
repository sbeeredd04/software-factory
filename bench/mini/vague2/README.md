# Vague-to-tight held-out set (vague2)

Six fresh tasks in the format of [bench/mini/vague](../vague/README.md), written by an agent that read only
that README, its validate.py and one example task: no factory code, docs or results. The set exists to
confirm, on tasks nobody tuned against, the fixes found on the first six (H26 to H28).

| Task | Repo | Kind |
|------|------|------|
| lend-holds | lenddesk | feature: holds queue for titles whose copies are all out |
| lend-due | lenddesk | bug: due dates fall on Sundays or closed dates |
| lend-fines | lenddesk | conflict: README, CHANGELOG and code disagree on the daily fine and grace period |
| bake-cancel | bakebook | feature: cancelling orders, with a deposit refund rule |
| bake-dozen | bakebook | behaviour change: the bulk discount becomes a baker's dozen |
| bake-deposit | bakebook | conflict: README, CHANGELOG and code disagree on the deposit rate and threshold |

Both repos are fictional, stdlib only, about 520 lines each. Check the set with
`python3 -B bench/mini/vague2/validate.py`; run it with `bench/run.py --tasks-dir bench/mini/vague2`.

Authoring notes: lend-holds R03 also needs R05's set-aside behaviour to pass; the feature tasks name their
methods in a Roadmap section of the base README (tagged `D`); some solutions update visible tests where a
requirement changes a pinned value.
