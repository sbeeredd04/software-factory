# Website bench (W1, core scope)

Held-out website build bench for the WEB-SCALE pre-registration
(`docs/research/factory-v2/lab/experiments/website-scale/HYPOTHESIS.md`). Only domain-neutral harness code
lives here. The product, brief, round notes, contract, skeleton, reference implementation, hidden tests,
answer key and planted breaks live in the sealed annex `sealed/`, which is git-ignored; only its digest is
committed in `SEALED.sha256`.

| File | Purpose |
|---|---|
| `bench_build.py` | assembles a graded build: a base tree plus the canonical harness-owned files of one round |
| `checks.py` | bench validation V1 to V7 (pre-registration section 14), no model calls |
| `seal.py` | seals the annex: per-file listing kept inside `sealed/`, one digest over it committed |
| `SEALED.sha256` | that single digest |

Sealed annex layout (names only): `BRIEF.md`, `rounds/`, `contract-src/`, `owned/` (config, platform v1
and v2, start, test, fixtures), `skeleton/`, `reference/`, `tests/` (pytest over HTTP), `features.toml`,
`rules.toml`, `answers.toml`, `breaks/`, `upgrade/`.

Run the checks (needs the sealed annex, Python 3.11+ with pytest, Node 22+):

```
python3 bench/website/checks.py                 # all of V1-V7
python3 bench/website/checks.py --only V1,V5    # a subset
```

The report goes to `sealed/checks-report.json`. Seal after any change to the annex:
`python3 bench/website/seal.py`.
