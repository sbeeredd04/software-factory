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
