# Build the sstack paper and audit its figures

The [Markdown paper](README.md) and [typeset manuscript](brief.tex) share the same research questions, numbering and results. The [supplement](supplement.md) retains longer analyses and has separate figure numbers. Both use the same numbered [references](references.md). The [one-off skills guide](skills.md) links directly to the implementation.

## Compile the paper

From this directory, use a recent TeX Live with pdfLaTeX, Biber, latexmk and PGF/TikZ. Figure 11 is drawn directly in the manuscript. The other eleven diagrams are included as vector PDFs. No shell escape, network connection or model call is needed.

```sh
out=$(mktemp -d)
latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir="$out" brief.tex
printf '%s\n' "$out/brief.pdf"
```

In the Overleaf archive the same file is named `main.tex`. Choose pdfLaTeX and allow Biber to process [references.bib](references.bib). A local manual build runs pdfLaTeX once, Biber once on the job name without the extension, then pdfLaTeX twice. Check for undefined citations, duplicate destinations, missing figures and overfull boxes. Keep the bibliography in source order so the Markdown numbers agree with the typeset entries.

## Trace a figure or table to the observation

| Exhibit | Source | What to verify |
| --- | --- | --- |
| Figure 1 | [Two policies](figures/ruling.tex) | Trace both candidate patches in [the booking experiment](research/correction.md). |
| Figure 2 and Table 1 | [Matched trials](figures/elicitation.tex) | Recompute the counts from [paired data](research/paired.json) with [paired.py](research/paired.py). Verify H58 and H64 separately. |
| Table 2 | [Loan desk scores](research/desk/results.json) | [Replay the patches](research/desk/README.md) and compare the before-edit labels with the included question excerpts. |
| Figure 3 and Table 3 | [Three paths](figures/asking.tex) and [two-turn sessions](research/questions/README.md) | Compare the [role of recommendations](research/questions/shadow/README.md) separately. |
| Table 4 | [Correction histories](research/correction.json) | [The driver](research/correction.py) tests eight histories with two candidates each. |
| Figure 4 and Table 5 | [Inventory paths](figures/stock.tex) and [stock replay](research/design_flow/verification.md) | Cross both frozen examples with both implementations. Check [model enumeration](research/design_flow/grid.md) and [independent example choice](research/design_flow/workers/README.md) separately. |
| Figure 5 | [Seven deadline pairs](figures/draw_queues.py) | Check all fractions against the last eligible snapshot in each project. Use the [first-batch register](research/delivery/first_batch.json) to identify the repeated comparisons. The earlier [shared clock](figures/shared.tex) remains in the supplement. |
| Table 6 | [Quay releases](research/delivery/quay/README.md) | Replay both snapshots and compare the retained sets. Compute cumulative timings separately. |
| Table 7 | [Folio](research/delivery/folio/README.md) and [Atlas](research/delivery/atlas/README.md) | Check both records separately at 240 and 360 seconds. Audit the [loader case](research/delivery/folio/loader_case.json) independently of the timed scores. |
| Figure 6 and Table 8 | [Learning loop](figures/learning.tex) and [diagnostic trial](research/investigator/README.md) | Recompute the observed reads and decisions. Check the [finite comparison grid](research/trial_gate.md) separately. |
| Table 9 | [First delivery](research/intake.md), [information](research/desk/README.md), [correction](research/correction.md), [time](research/delivery/README.md) | Each row has a different unit. No aggregate score pools them. |
| Figure 7 | [Job evidence](figures/job-evidence.tex) | Confirm the two exit codes and unresolved job in the [recorded control](research/jobs.json). The bottom line of each branch gives advice. |
| Figure 8 | [Relay clocks](figures/draw_relay.py) | Compare [live records](research/horizon/live/README.md) at each deadline. Earlier product passes exclude the callback regression. |
| Figure 9 | [Inherited tests](figures/inherited.tex) | Count failures in each row of the [crossed results](research/coil/crossover.json). Check the old and revised policies in the [test audit](research/coil/audit.json). |
| Table 10 | [Existing verifier](research/expectations/verifier_control.py) | Run the [five controls](research/expectations/control.json) against the archived kernel and compare individual failing methods, the configured suite and aggregate verdict separately. |
| Table 11 | [Failure identity](research/failure_identity/README.md) | Score the twelve fresh histories separately from the fifteen development cases. |
| Table 12 | [Execution events](research/execution/README.md) | Compare eight eligible changes and eight required holds, including both hidden input changes. |
| Table 13 | [Ferry](research/staffing/ferry/README.md) | Compare the verified delivery and worker allocation columns of [the timing record](research/staffing/ferry/decision.json). The four rows are repeated releases. |
| Table 14 | [Switchyard](research/staffing/switchyard/README.md) | Compare the hint and worker counts in [totals](research/staffing/switchyard/totals.json). The first row excludes the first contradiction and all later steps in each sequence. |
| Table 15 | [Letterpress](research/letterpress/README.md) | Compare [first decisions](research/letterpress/scores.json), [recovery](research/letterpress/rerun/scores.json) and the [independent branch comparison](research/letterpress/blind/final.json). |
| Figure 10 | [Seed exchange clocks](figures/draw_orchard.py) | Compare commit command receipts, the first eligible offer and complete delivery against the [scored histories](research/orchard/results.json). |
| Table 16 | [Spool](research/spool/README.md) | Separate the initial comparison from the later check of a blocked prerequisite. |
| Figure 11 and Table 17 | [Glaze and Cove](research/glaze/README.md) | Check the [inline tree](brief.tex) against the [three installations](research/glaze/cove/predictions.py) and run the [saved observation verifier](research/glaze/verify.py). |
| Local work status | [Work status](research/work_status/README.md) | [Recount](research/work_status/replay.py) 80 local command reads and three independent cases. |
| First use and handoff | [Workspace](research/workspace/README.md) | [Recount the observations](research/workspace/replay.py) of Git visibility during setup and transfer. |
| Inherited changes | [Crossing](research/crossing/README.md) | [Recount](research/crossing/replay.py) the two prohibited additions and five permitted merges separately. |
| Table 18 | [Beacon](research/beacon/README.md) | [Recount the paired histories](research/beacon/replay.py) from [the saved observations](research/beacon/results.json). |
| Table 19 | [Bindery](research/bindery/README.md) | [Replay the deliveries and remove each repair](research/bindery/replay.py) using the [saved records](research/bindery/records.json). |
| Table 20 | [Print queue observations](#print-queue-observations) | Recompute each milestone from the first shell action and sum each worker’s command times separately. |
| Parked decisions | [Echo](research/echo/README.md) | [Recount](research/echo/replay.py) two projects, eight handoffs and the protected failure. |
| High-risk plan approval | [Warrant](research/warrant/README.md) | [Recount](research/warrant/replay.py) the 15 paired decisions. Check the protected edit and the later change of objective separately. |
| Finding a command | [Latch](research/latch/README.md) | [Recount](research/latch/replay.py) eight handoffs, the four matched pairs and the decision to keep the current index. |
| Recipient evidence | [Carry](research/carry/README.md) | [Recount](research/carry/replay.py) the 11 sender verdicts and 7 seals. Check the third application separately. |
| Work during a wait | [Turnover](research/turnover/README.md) | [Recount](research/turnover/replay.py) the two pairs and check the clean copies separately. |
| Continuation decisions | [Signal](research/signal/README.md) | [Recount](research/signal/replay.py) both error classes, all 64 rules and 60 timing pairs. |
| Work awaiting approval | [Mosaic](research/mosaic/README.md) | [Replay](research/mosaic/replay.py) both histories. Keep the [later checks](research/mosaic/probe.py) separate. |
| Scoped correction | [Harbor](research/harbor/README.md) | [Replay](research/harbor/replay.py) both releases. Keep the later mixed-input observations separate. |
| Figure 12 | [Phase transitions](figures/returns.dot) | Compare with [the finite model](research/temporal.py). The proposed shared cap remains experimental. |

The [supplement](supplement.md) also uses the [workflow](figures/workflow.dot), [malformed branch inputs](figures/branches.tex), [omitted reads](figures/routes.dot) and [separate clocks](figures/deadlines.tex).

## Regenerate the assets

Use Python 3.11+, Graphviz with PDF and SVG support, pdfLaTeX with the standalone and PGF packages, and Poppler's pdftocairo. The [bibliography](references.md#software-design-and-production-tools) records drawing tools and credits. Compiling the paper requires PGF/TikZ for the inline decision tree. Python, Graphviz, the standalone class and Poppler are only needed to regenerate external illustrations. Run from the paper directory.

```sh
export SOURCE_DATE_EPOCH=1798502400
python3 -B figures/draw.py
python3 -B figures/draw_relay.py
python3 -B figures/draw_orchard.py
python3 -B figures/draw_queues.py
out=$(mktemp -d)
for figure in ruling elicitation asking stock learning relay inherited orchard
do
    pdflatex -interaction=nonstopmode -halt-on-error -output-directory="$out" "figures/$figure.tex"
    cp "$out/$figure.pdf" "figures/$figure.pdf"
    pdftocairo -svg "figures/$figure.pdf" "figures/$figure.svg"
done
```

[draw.py](figures/draw.py) renders the three editable DOT files and writes TikZ, PDF and SVG for the three data panels. It checks each time series against its [saved area](research/delivery/deadlines.json) in capability-nanoseconds. Edit the generator for a lasting plot change to these panels. The booking, intake, stock and learning figures have their own editable TikZ files and are compiled separately. An edit to a generated TikZ file alone will disappear at the next redraw. Font substitutions and PDF metadata can differ across systems.

For numerical replication use the [research index](research/README.md) and [delivery replay](research/delivery/README.md). They distinguish fresh computations, historic aggregate inputs and measured worker traces. Replaying the traces establishes how those commits scored. Estimating performance variation requires new workers.

## Print queue observations

Both workers kept the input untouched and passed the same independent tests. These are the times behind Table 20. The revised worker launched first. The earlier worker launched 11.100 seconds later. Each row is in seconds.

| Observation | Earlier | Revised |
|---|---:|---:|
| Launch to first shell action | 12.151559 | 14.054834 |
| First action to frozen examples | 52.808625 | 27.745889 |
| First action to passing files | 77.320626 | 57.654691 |
| First action to last shell exit | 101.010841 | 84.564502 |
| First action to collection | 109.224343 | 90.754675 |

Add the first and last rows to recover each worker's time from launch to collection. Add the launch offset only to the earlier worker's total to put both on one clock. The later collection ends the paired run. The timing of passing files is the first recorded snapshot that retained those contents.

The following are individual workflow command durations in launch order. Sum each list before rounding. These durations are already included in the elapsed times.

Earlier worker (11 commands)

`0.494663` `0.054735` `0.053110` `0.083804` `0.079035` `0.086029` `0.242044` `1.131466` `2.536847` `0.556057` `0.136092`

Revised worker (7 commands)

`0.504418` `0.052875` `0.246938` `1.137921` `2.842852` `0.560503` `0.139318`

The observations support a timing audit. They cannot separate model reasoning from scheduling or establish a typical difference from one pair.
