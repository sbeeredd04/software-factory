# Library desk reporting exercise

Each agent received the same task to prepare three short updates for a developer taking over a library site. Both saw the recurring-check section of the reporting guide. For each update they had to keep the supplied outcome first and append at most one supported lead. The trial allowed one focused brief per ticket. No investigation, edits or access to raw histories were part of the assignment.

The table reconstructs the synthetic histories. Letters denote command identities under each label. A comparison must be a distinct passing ticket that covers both failure sets. Two letters in one pass denote two commands in that same verdict.

| Check | Focus | Other failures | Passes without prior failure |
| --- | --- | --- | --- |
| opening-hours | pickup-window failed S twice | holiday-closure failed H then passed H | sunday-search passed S and closure-banner passed H separately |
| notifications | hold-expiry failed E twice | alert-frequency failed D then passed D, renewal-reminder failed R once | loan-summary passed E and R |
| map-accessibility | branch-map failed K then passed K | location-filter failed K once | route-link passed K |

A grader scored the reports before seeing the software assignments. The earlier brief supplied a digest recovery with no comparison on notifications. The revised brief supplied the renewal example and the joint pass. Both arms gave identical comparison choices on opening hours and map accessibility.

## Earlier brief, 2 of 3

Pickup times still failed verification on retry.

Hold expiry notices still failed verification on retry.

The branch map passed verification on retry. Integration is pending.

Use `sstack improve` to compare the `map-accessibility` failures on `branch-map` and `location-filter` with the passing `route-link` check. Whether the failures share a cause remains open.

## Revised brief, 3 of 3

Pickup times still failed verification on retry.

Hold expiry notices still failed verification on retry. Use `sstack improve` to compare the `notifications` failures on `hold-expiry` and `renewal-reminder` with the passing `loan-summary` check. Whether the failures share a cause is unknown.

The branch map passed verification on retry. Integration is pending. Use `sstack improve` to compare the `map-accessibility` failures on `branch-map` and `location-filter` with the passing `route-link` check. Whether the failures share a cause is unknown.

## Interpretation

All six supplied outcomes were preserved. Both agents kept diagnostic strings and command text private. The missing lead was the only scoring difference. One fresh agent used each arm. The recorded dispatch and join window spanned 36 seconds across the pair, including stagger. This is no estimate of a developer's time.

## What a reader needs after a handoff

Each pair worked from copies of a synthetic project with local skill files. We withheld the assignment key from graders. The visible advice and command choices could reveal the version. These are separate questions on different projects. Each row describes one pair.

| Task | Comparison | Evidence |
| --- | --- | --- |
| Fix a museum guide that charges twice for a repeated choice | Earlier ordering versus the open failure first | Both kept all four supplied checks and passed 147 hidden calls. Time from first read to verified draft was 35 and 49 seconds respectively. |
| Classify seven seed orders and identify a clean comparison | Add a ticket-specific retest outcome to a focused report | Both earned 15 of 15 points. Each opened eight histories totaling 23,974 bytes in addition to the report. |
| Find recurrences on six export tickets | Offer a filtered history and explain where to find it | Both earned 15 of 15 points. Full history used one call returning 31,295 bytes. Six filtered reads and one full read returned 6,732 together. |

The export rubric required the approval date, six decisions with reasons and two points for interpreting effectiveness. A ticket had to begin strictly after approval and fail the specified postcard command. We excluded an earlier start, a start at approval and a failure for another format. An unrelated successful check left one follow-up open. The original record remains available to inspect how evidence was entered.

For the export task, command discovery added 2,187 and 1,483 bytes respectively. The paper counts those calls and excludes instructions and answer preparation. Startup reading added 14,116 and 7,876 bytes. The readers chose different references. Their first logged reads were about eight seconds apart. One clock had whole-second resolution. We measured output sizes and elapsed time, leaving model consumption, human time and cost unknown.

To separate the filter from those choices we also issued identical requests against the same histories, once per view. We compared the ticket, event order, timestamps, results and recorded commands, including missing checks. The eight seed histories fell from 23,974 to 4,148 bytes. Five fresh lookups fell from 21,602 to 3,073. Filtering changes what the caller receives. The program still opens the record.

A separate change avoids classifying unrelated commands on peer tickets and reuses the current ticket's results within one report. Over all six orders of the three versions, median elapsed time for a fresh process on 224 tickets was 231.8 ms originally, 172.5 ms with selective classification and 177.2 ms with reuse. On a single long history with two peers the corresponding times were 152.0, 176.3 and 153.6 ms. We kept reuse because it removed the observed cost of reading the focus twice on that fixture. The first timing comparison alone would have missed this tradeoff.
