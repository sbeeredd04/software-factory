# Did a test arrive before the design choice?

**None of the 12 workers submitted a test before selecting a handler.** Every
worker submitted the policy and tests in the same assistant message, policy
first. Every final suite exposed the plausible faulty alternative and every
submission passed. Adding the design guide produced no observable improvement
in this trial. These records cannot tell us when the worker considered the
case or whether earlier tests would have saved work.

| Instructions | Earlier distinguishing test | Final distinguishing test | One test ruled out both wrong handlers | Correct policy | Accepted | Advisor flag |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Plain Claude Code | 0/3 | 3/3 | 2/3 | 3/3 | 3/3 | 3/3 |
| pstack Poteto Mode | 0/3 | 3/3 | 2/3 | 3/3 | 3/3 | 2/3 |
| Earlier sstack | 0/3 | 3/3 | 2/3 | 3/3 | 3/3 | 2/3 |
| Revised sstack with design guide | 0/3 | 3/3 | 2/3 | 3/3 | 3/3 | 3/3 |

## Why two out of three is the ceiling

In the reader project, moving forward, rewinding, delivering a stale update
and resuming gives page 20. The original handler returns 90 and the plausible
alternative returns 80. In the seats project, replaying an old expiry after a
new hold should leave the new holder in place. Both projects allow one final
observation to rule out both wrong handlers.

The directory project requires two observations. Immediately after hiding a
profile, search should omit it. The original handler still lists it. After
rebuilding search, the alternative lists it again. After any visibility change
the alternative agrees with the reference, and after any rebuild the original
agrees. All three agree initially and on every output except search. Only the
last output of each example is scored. **No single directory example can fail
both wrong handlers.** All four directory suites caught each error separately.
This ceiling and the suite-level check are observations from reviewing the
results. The [frozen scoring rules](PROTOCOL.md) remain unchanged.

## What the trial compared

Each worker received the same [project files and request](fixtures.py) for
its case and chose among three described handlers. Workers could read files
and write complete JSON documents. No worker implemented the underlying
handlers or received grading feedback. Plain received only common instructions.
The other arms added [pstack Poteto Mode](https://github.com/cursor/plugins/blob/515153c48278e228906827ef27ff4b20584603b8/harness/pstack/claude-code/skills/poteto-mode/SKILL.md),
the [earlier sstack entry](entries/before.txt), or the
[revised entry](entries/after.txt) plus its [guide](entries/design.txt).
Several lines changed between entries. No installed workflow, verification
gate or other reference files were available.

All twelve sessions returned success on Claude Code 2.1.358 with
`claude-sonnet-5-6` at medium effort. Host-reported costs sum to USD 2.4861895.
Although project tools were limited to Read and Write, ten sessions recorded
a server-side Advisor event. Only the pstack reader and earlier sstack
directory runs lacked the flag. It records presence alone. We cannot isolate
Advisor's contribution. Each cell has one attempt, the choices were explicit,
and no revision round measured rework. These data cannot rank installed
stacks or estimate developer time saved.

## Replay the scores offline

From this directory, run the following with Python 3.11 or newer.

```sh
python3 -B oracle.py | cmp - results.json
```

The [oracle](oracle.py) checks the [input manifest](frozen.sha256), including
the [pstack digest file](pstack.sha256). The upstream entry itself is outside
this bundle. Replay grades the [recorded writes and final files](observations.json)
and compares the output byte for byte with [published scores](results.json).
It makes no model calls. A group identifies one assistant message. Only the
last examples snapshot in a strictly earlier group than the first successful
policy write can receive early credit. A qualifying example can earn detection
credit even if another example is invalid. Acceptance also requires a valid
passing suite, independent policy checks and the recorded protection check.
The latter checked top-level names and unchanged README contents. Replay
uses that recorded flag and cannot reconstruct the original workspaces.
