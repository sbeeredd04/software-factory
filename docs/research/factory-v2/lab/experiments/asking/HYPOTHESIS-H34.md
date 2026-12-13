# H34: a stronger judge model

Pre-registered 2026-12-11, before any H34 call. Follows [RESULTS-H33.md](RESULTS-H33.md).

Theory: the Haiku majority judge's remaining false hits name a neighbouring rule next to a real
question. A stronger model should separate "asked about R02" from "R07 is mentioned nearby".

Method: identical to H33 (prompt v2, six runs, two majority-of-three sets, H31 strict gold) with
`claude-sonnet-5-5` as the judge model. No prompt change.

| # | Prediction | Falsified if |
|---|---|---|
| 1 | Held-out recall >= 0.90 | below |
| 2 | Held-out precision >= 0.90 | below |
| 3 | Arm recall spread <= 0.10 | above |
| 4 | A vs B Jaccard >= 0.95 | below |
| 5 | Cost per message (three calls) <= $0.02 | above |

Secondary, stated in advance: agreement with labeller 1 at or above the labellers' own 0.893.

All five hold: propose the Sonnet majority judge for `simuser.py` behind a flag. Otherwise: propose the
Haiku majority judge as the instrument, with the H33 human-agreement figures as its stated limit, and
leave the choice as an open project decision.
