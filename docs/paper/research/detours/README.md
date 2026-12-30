# When is a side issue worth investigating?

Working through the queue in order delivered 11 of 45 assignments in a four-finding model. Working on the assigned checks first delivered 32. A diagnostic before any repair delivered 33 and a limited search delivered 32. With eight findings the four policies delivered 3, 36, 57 and 52 of 81. Every assignment had the same 13-unit budget and one mandatory final check. The longer queue is a shift within this model. There are no human or agent trials here.

The [plan](PLAN.md) fixes the prices, supervision, distributions and decision criterion. The [original runs](results.txt) include outcomes under changed budgets and prices. No policy met the criterion. All policies kept the protected reader because the model rejects damaging changes. Real software could have unobserved regressions.

In [exploratory comparisons](FOLLOWUP.md) a worker traced only the remaining failed delivery check instead of searching the queue for a cause. This delivered 41 of 45 and 73 of 81 when the trace identified the correct input. That advantage disappeared when the blocker was already near the front or absent. Under a [failed lookup](STRESS.md), it delivered 20 of 45 and 20 of 81. It still spent two units before searching. An unavailable diagnostic can cost more than the work it might save.

Run these from this directory with Python 3.11 or later. Compare output with [the original](results.txt), [the follow-up](audit.txt) and [the sensitivity check](stress.txt). The audit checks 3,024 finite simulations including repeated conditions. These are dependent cases.

```sh
python3 -B replay.py
python3 -B audit.py
python3 -B stress.py
```

The follow-up used the same cases after scoring. A fresh test should vary whether the failing check reliably identifies its input and measure the cost of finding that out.
