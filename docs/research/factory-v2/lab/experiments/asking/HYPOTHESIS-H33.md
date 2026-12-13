# H33: majority-of-three judge

Pre-registered 2026-12-11, before any H33 call. Follows [RESULTS-H32.md](RESULTS-H32.md).

Theory: the H32 judge's misses and false hits vary between runs (run-to-run Jaccard 0.84), so much of
its error is sampling noise. A requirement counted only when at least two of three independent calls
count it should cut false hits and raise agreement, at three times a cost that is already small.

Method: prompt v2 from H32, unchanged, same model and container. Three fresh calls per message on all
116 messages, then a second full set of three for stability. Gold: H31 strict labels. No tuning.

| # | Prediction | Falsified if |
|---|---|---|
| 1 | Held-out (H28 + H30) recall >= 0.90 | below |
| 2 | Held-out precision >= 0.90 | below |
| 3 | Recall spread across arms <= 0.10 | above |
| 4 | Two majority sets agree, Jaccard >= 0.95 | below |

All hold: wire the majority judge into `simuser.py` behind a flag and re-run vague asks on a fresh
set. 2 fails: the prompt over-reads neighbouring rules, so try a stronger model (pre-registered
separately). 4 fails: majority voting does not fix stability.
