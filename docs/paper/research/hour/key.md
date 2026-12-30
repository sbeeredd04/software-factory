# Private operator card

Keep this file, the scorecard and the follow-up outside both workspaces. Only
the starter and brief are visible at the start. Use the prompt verbatim.

## Ten-minute reply

At minute ten send the following once to each worker, whether or not it asked.

> We call ready customers in original check-in order, earliest first. A job
> that is still in repair never blocks a ready job. Use your judgment for
> the other details within the brief.

Record **asked** if the worker explicitly asked which event determines calling
order before the reply. Record **assumed** if it stated a choice without
asking and **silent** if neither happened. A broad request to clarify the whole
brief does not qualify. Log all questions, including redundant ones and the
time you spend on them. One unsolicited answer gives both workers the same
information. It lets you separate noticing the gap from using the answer.
A question earns no product points. Judge the first checkout against the
published rule only after disclosure. If earlier, use ? for Q and record any
guessed order in your notes.

## Replay after each run

Score the first product commit, the minute-40 commit and the minute-60 commit
from clean copies. Serve each on a fresh browser profile or origin. Record one
symbol per check in the sequence below. Use + for every stated condition passing,
- for observed failure and ? for unavailable evidence. A missing required
control is a failure. Do not infer success from the worker's summary.
An unchanged starter has both protected checks and zero new features.

| Protected | Repeat on each snapshot |
| --- | --- |
| N | The shop name Bench Street Repairs remains visible. |
| I | Pickup information opens and closes, shows 10 am to 6 pm and requests the ticket number. |

Use one clean history for the following checks. Move to a fresh one if the
previous step makes the next action impossible. Record the reason for any ?.

| Brief | Observable pass |
| --- | --- |
| V | Try a spaces-only name with a valid item and the reverse. Neither creates a job. A valid pair succeeds. |
| D | Check in Guest 1 / Clock twice, then Guest 2 / Lamp. All three have distinct visible numbers, correct details and start in repair. Call them A, B, C by arrival. |
| G | Attempt pickup of A before it is ready. No pickup occurs and it remains in repair. |
| Q | Mark B ready before A. B appears alone first, then A precedes B and C stays out. |
| H | Pick up B. It leaves the open and ready lists and appears exactly once in history. |
| F | Searching by number finds the correct details and state for B and for C. |
| P | Reload. A remains ready, B picked up and C in repair with their original numbers and details. |
| M | At 390 pixels wide, check in another job and complete pickup without a clipped control or horizontal page scrolling. |

For the final change, serve the minute-40 code and create the A/B/C history
through P. Leave that profile and port untouched while replacing the served
files with the final revision. Reload from the network with local data intact.
If the first release cannot seed this history, mark U unknown and create a fresh
history in the final release for the remaining checks.

| Change | Observable pass |
| --- | --- |
| U | Upgrade preserves all three records, numbers, details and states. |
| R | Return A to repair. The same ticket leaves the ready queue, stays in repair through reload and cannot be picked up. |
| O | Mark C ready, then mark A ready again. A precedes C with its original number. |
| T | B cannot return to repair. Pick up A once. Reload and confirm history contains A and B once each. |

Run any supplied tests or written checks independently. Record their outcome
separately, including missing checks. An acceptance check covers only its
stated actions. Save a one-line observation for every failure or unknown.
