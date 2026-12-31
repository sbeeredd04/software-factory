# Local handler cost

Python 3.11+ and stdlib only. Supply baseline and candidate checkout roots. Baseline-only preflight reports deterministic observations without publishing timing. The baseline module digest is pinned to e258748d. Each child starts fresh under its target checkout. The two simple alternatives replace only the baseline evidence selector in memory. Baseline and candidate keep their actual selectors. All four call the real brief command handler with in-memory run and empty lesson inventories. No project state, command execution, paid run or service is involved.

    python3 -B benchmark.py BASE > preflight.json
    python3 -B analyze.py preflight.json
    python3 -B benchmark.py BASE CANDIDATE > raw.json
    python3 -B analyze.py raw.json > summary.json

## Outcomes

One label, one focused ticket and N additional failures. All except empty have N pass-only tickets covering the focus. Per-peer command coverage must come from one pass. The first alternative tries eligible failures by ticket ID. Contrast tries recovered failures first for open focus, then still failing, then unknown. Both use the baseline rule to select the narrowest qualifying pass. A recovered focus only considers open peers when available. A miss retains the old examples. No open cases or no focus preserves baseline. The expected examples, comparison IDs and unchanged-output checks live in analyze.py. A repeated result with varying outputs between hash seeds aborts the run. The output digest and bytes use compact sorted JSON for exact comparisons.

- Easy at 64 and 1024 has an immediate comparable recovery. Both at 1024 also offers an earlier open match.
- Miss at 256, 512, 1024 and 2048 has distinct recovered peers with independent commands missing from every pass. Every pass covers the focus and a distinct extra command.
- Hidden at 1024 has just one suitable peer, unresolved and lexically last after unrelated recoveries. Global inspects the same history with no focus.
- Recovered at 1024 has an uncovered open failure and a compatible recovery before a covered open failure. Settled has no unresolved tickets. Empty has no pass-only tickets.
- Overlap at 1024 repeatedly requires two extra commands. Each occurs in half the passes but never together.

## Cost

Four serial blocks use hash seeds 41 through 44. A balanced order puts each arm in each position once and each arm immediately after every other arm once. Each child warms on 64 peers, then makes one measured handler call per workload. Garbage collection runs before each sample. A 12 second timeout per child fails closed. Times exclude generation, startup, imports, I/O, hashing and serialization. Each sample records process CPU and monotonic wall nanoseconds. Summarize medians of absolute times, within-block ratios and differences relative to baseline. Flag a median within-block process CPU ratio of at least 9 for miss at N=2048 vs N=512. A pure quadratic term grows by 16 over that span. Smaller ratios do not exclude quadratic work. A naive exhaustive scan can visit N squared pairs. These descriptive measurements cannot estimate production frequencies, model tokens, investigator effort or causal benefit.
