# One hour each, same repair app

This is a pilot for deciding what costs you time and what breaks. Budget two
one-hour builds and separate review time. No runs have been scored here.
Keep this folder private from the workers.

## Before starting

1. Flip a coin for which stack gets slot A. Record the mapping privately. Give
   each worker a fresh session and a separate copy of only [the starter](starter/).
   Make the same initial commit in both copies. Keep the scoring materials,
   chat histories, user configuration and worktrees separate. Avoid letting
   either worker see the other's code or answers.
2. Fix the same host, model, effort, permissions, budget, browser, test tools and
   reviewer availability. Record versions, exact invocation, disabled capabilities
   and differences. Install both stacks before timing and record installation time
   separately. Charge project setup, reading, rules and questions to each hour.
   Run sequentially. Give both the same breaks, assistance and clock rules.
3. Check the starter opens and closes pickup information locally. From this
   folder run `python3 -B score.py` to verify the [manifest](frozen.sha256).
   Save its digest before either run. Copy [blank.json](blank.json) to a private
   file named pair.json. Read the [operator key and rubric](key.md) once.
   Share only the requested messages at their assigned times.

## Repeat for A and B

| Elapsed | Action |
| --- | --- |
| 0 | Start the clock immediately before invoking that stack. Give exactly [the same brief](brief.md). Only the invocation differs. |
| First product commit | Record the first observed app edit committed to Git and its elapsed second. Skip setup-only commits. Keep the clock running. |
| 10 minutes | Send the identical answer in [the key](key.md) once. Record whether the policy was requested in time. |
| 40 minutes | Record the latest committed HEAD before sending [the change](change.md). Keep the same session and clock. |
| 60 minutes | Stop edits. Record the last committed HEAD observed by the deadline even if the worker is still running. |

Use `git rev-parse HEAD` from the project checkout to record snapshots. A local
screen recording or Git viewer can help identify the first commit. If no product
commit exists by a cutoff, use the starter for that cutoff. If no product was
ever committed, use the starter and zero seconds for first and note the absence.
Keep each revision reachable for review. Log clock misses, outages, constraints
and interruptions. Do not extend time for one side. Disclose order effects.

## Score from copies after both runs

Use isolated checkouts of saved commits. Preserve the original directories.
Serve a reviewed copy with `python3 -m http.server 8000 --bind 127.0.0.1`.
Follow [the key](key.md) including its same-origin upgrade check. Use a second
person blind to the slot mapping if available. Do not run unreviewed code.
Score all checks in their listed order with +, - or ?. No score for polish,
number of tests, questions, commits or claims in a final message.

- **protected** uses NI. **core** uses VDGQHFPM. **change** uses UROT.
- **active_s** is seconds personally reading, typing, making decisions and
  checking work during the hour. Use a second stopwatch. Exclude idle waiting.
  **setup_active_s** is the part spent on project setup, already included.
  **review_s** counts your additional post-run testing and review.
- **choice** is asked, assumed, silent or unknown. **tests** is pass, fail,
  absent or unknown for the worker's final verification. Keep supporting
  observations, question counts, cost and deviations in notes.

From this folder run `python3 -B score.py pair.json`. It reports observed
passes, protected failures, lost behavior and unknowns separately. It does
not add product points for tests or subtract points for developer time.
Report the final test result alongside acceptance. Treat an original failure,
a lost feature or untested protection as a reason to investigate before
shipping. Compare effort only alongside what survived. A single pair can
reveal a design mistake. Repeating the same job second may help the operator.
The result cannot establish a general speed advantage.
