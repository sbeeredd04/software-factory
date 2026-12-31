# Focused peer selection holdout

Run the replay from this directory with two trusted sstack checkouts, Git and Python 3.11 or later.

```sh
python3 -B replay.py /path/to/baseline /path/to/candidate
```

The baseline was `e258748dc6bf28e370d06c800c05b42456583795`. Use the revision containing the peer selection change as the candidate. The replay builds 10 temporary Git projects and records 66 tickets through the baseline CLI. Both versions inspect the same histories. Synthetic evidence commands are data and never executed. The temporary projects are removed on exit.

| Frozen criterion | Baseline | Candidate |
| --- | ---: | ---: |
| Focused discovery scenarios met | 0/7 | 7/7 |
| Expected comparisons found | 0/8 | 8/8 |
| Protected focused reports retained | 19/19 | 19/19 |
| Unfocused reports retained | 20/20 | 20/20 |
| Recovered focus changed, advisory only | 0/1 | 1/1 |

Two failed tickets need a single independent passing ticket covering every command that failed on either ticket. Separate passes cannot be combined. The legacy control uses uniformly unnamed checks. A report can cite two failures and still have no comparison. The ranking case tests two comparisons below the original three-item cutoff. For the recovered focus `language/landing`, the candidate cites `menu` and passing ticket `copy`. This valid change earns no discovery credit.

The 27 focused requests run through both executable names. Each project also gets an unfocused index and brief. All 74 calls per version exited successfully with no stderr, synthetic command or diagnostic disclosure, alias disagreement or observed project changes outside Git metadata. The script checks the exact stdout bytes by hashing the sorted report sequence for each version. Even a formatting change can fail that check.

In `cases.json`, each ticket lists attempts in order. Each attempt gives a result and one or more `check:command` pairs. A dash means no command was recorded. Each expected lead lists the peer or permitted peers and the passing ticket. A null peer allows the retained example, and a null comparison requires abstention. Counts follow failed tickets, later passes, still failing, unknown and pass-only tickets. Expanding the inputs reproduces the frozen JSON digest checked by the script.

These synthetic cases share histories. They measure selection and preservation on a fixed sample. They cannot establish a common cause, production frequency, time saved or effects on human decisions.
