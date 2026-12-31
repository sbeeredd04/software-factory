# Turnstile

Across two local CLI products and five scenarios each, **false passes on a defective branch fell from 6/10 to 0/10**. Duplicate `landed` records fell from **2 to 0**. Git showed one integration per lane throughout. Each final product passed all 90 output checks before and after retry.

## What the branch inherited

We verified independent price and packing changes, merged price into `dev`, then branched before packing landed. After recovery we deliberately restored the old price on that branch. The [plan](PLAN.md) proposed changing `code`. The experiment kept `code` constant and added `mark`, which multiplies the code by the quantity. The new report worked, but every quantity from 1 through 30 cost too little. Verification should catch the inherited price regression and skip the later packing change. We never merged the defective branch.

## Why verification missed the price change

On both products, the baseline skipped price and passed the branch in three cases. The landing process died just before saving its receipt, died just after saving it, or acknowledged an external merge after packing landed. In each case the latest receipt pointed to a later tip outside the branch's history. Only the second case duplicated a receipt. Uninterrupted landing and recovery from the report phase caught the defect on both versions.

Recovery now reuses a saved receipt. When acknowledgment comes late, the later tip can still prove containment. Regression selection recognizes the verified price head already in the branch's history. These [observations](records.csv) cover controlled local runs. They establish a verification error, with no observed duplicate merge or release of defective code.

## Replay

From the repository root, run

```sh
python3 -IB docs/paper/research/turnstile/replay.py
```

This recounts the historical records and runs [products.py](products.py) to reconstruct and check both products and probes. It does not rerun the interrupted Git sessions. The [landing recovery tests](../../../../tests/test_landing_recovery.py) exercise the current implementation.
