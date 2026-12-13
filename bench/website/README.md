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
| `run_website.py` | the trial runner: arms x scope x seeds, one fresh container per round, resume, dry run |
| `web_trial.py` | one trial's round loop: round start and ops commit, sessions to the cap, grading, rows |
| `web_machine.py` | where the agent works: a bench container (`DockerMachine`) or a temp folder for tests |
| `web_grade.py` | hidden-suite grading outside the agent's container, majority over passes, per-round scoring |
| `web_director.py` | the simulated director: answers only from the answer key, logs every question |
| `web_layout.py` | caps, rounds, prompts, claims parsing and what each round stages for the agent |
| `PROMPT.md` | the domain-neutral primer every arm gets in its first session |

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

Run trials (bench containers only; the agent sees the brief, contract, skeleton, round notes and the
director channel, never the hidden tests, reference, answer key or breaks):

```
python3 bench/website/run_website.py --dry-run --seeds 0          # no model: a reference-copying agent
python3 bench/website/run_website.py --arms baseline,factory --seeds 0,1
python3 bench/website/run_website.py --resume bench/results/website-<stamp>
```

Each trial writes one `website-round/1` row per round and one `website-trial/1` row to
`bench/results/website-<stamp>/rows.jsonl`.
