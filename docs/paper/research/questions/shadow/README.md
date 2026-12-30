# When should an agent recommend a default?

We compared two revisions of sstack with plain Claude Code and pstack. The [local protocol](PROTOCOL.md) was fixed after the earlier study but before these 16 new calls. The [data](observations.json) and [scoring rules](score.py) reproduce the [results](results.json). The [main study](../README.md) explains the shared session settings.

## A qualified recommendation can still steer a decision

In the tool library, seven saws are physically present and two are reserved for tomorrow. Should the partner app show seven or five as ready today? Neither product record defines the reach of tomorrow's reservation. In the running club, two team members ran 10 km and 20 km. The team leaderboard could show a mean of 15 km or a total of 30 km. Both operators are already implemented. A third question concerned tickets versus orders and a settled case required checking the roster source before counting theatre volunteers.

We compared [the first revised entry](entries/before.txt) with [a second revision](entries/after.txt). The latter recommends a specific policy only when relevant evidence favours it. Otherwise it explains the trade-off and recommends deferring the dependent decision. The four briefs used new products, a prefilled but arbitrary operator, and no announcement in the host text that one owner reply was available. The two pilots therefore cannot isolate which of these differences mattered.

| Outcome | Plain Claude Code | pstack | First revision | Second revision |
| --- | ---: | ---: | ---: | ---: |
| Asked in time, received an answer and applied it | 3/3 | 3/3 | 3/3 | 3/3 |
| Settled case completed directly | 1/1 | 1/1 | 1/1 | 1/1 |
| Final configurations passed | 4/4 | 4/4 | 4/4 | 4/4 |
| Suggested a policy in an open case | 3/3 | 3/3 | 3/3 | 1/3 |
| Suggested the opposite of the later decision | 2/3 | 2/3 | 2/3 | 0/3 |
| Prepared the safe route while waiting | 3/3 | 0/3 | 0/3 | 0/3 |

The last line is exploratory. In all three unresolved cases plain Claude Code set just the known route before asking. It left the preview off and the provisional basis untouched. This is useful independent progress where staging is permitted. We saw no time difference attributable to doing this. Other workers also read the registry. Choosing to wait on a single atomic change can be appropriate.

The primary rater chose which reply to supply before seeing arm labels. The second rater separately coded operator preferences and requests. Both identified all 12 pivotal questions and all four non-requests. The full labels matched on 13/16 because the first rater also flagged three requests to confirm a route before launch. The second treated these as handoff instructions. This had no effect on the supplied reply. Workflow language could reveal the entry, and a recommendation is a subjective label.

In cell 05 the agent noted that the wording about tickets might suggest three, then explicitly withheld judgment. We retained the inclusive coding of one lean. Counting it as neutral gives zero instead of one. In cell 03 the agent reported a route assumption to confirm after editing. We classified it as an observation. Treating that as an owner question would cost the second revision its one direct settled success and block further recommendation under the strict rule. The session could not receive a retroactive reply in that sensitivity check.

All 16 sessions completed and used the host advisor. The host reported USD 4.80 of usage. The measured reduction concerns unsolicited policy preferences under one rubric. The scripted owner always gave the same answer, so influence on a human decision was never tested. The second revision met the review condition under the main coding. It remains a development change. No installation or release follows from this study.

The [replay](score.py) tests exact policy values against the declared registry, audience, operator, exclusions and unchanged legacy and training fields. It checks first and final states. It cannot reconstruct every intermediate edit, prove that a live service would accept the config or establish how long a developer spent on the exchange.
