# Did a warning save verification work?

**No.** On three checkouts with protected edits the warning named every pending
path before the first check started. It arrived inside `verify`. By the time
the caller could act, all six executions had started in both versions.

Adoption required earlier guidance and safe refusal advice in all three cases,
fewer check starts there and no extra steps on clean work.
The trial missed the check count requirement. Drop the new verification warning.
Keep the advice at the existing seal and land refusals and in the next step.
Commit only authorized work, preserve other edits in place and verify in an
authorized clean checkout if needed. This trial tested the combined change.
It did not exercise `land` or test that narrower revision.

## Six paired starts

The baseline first identified protected paths at seal. All three refusals
directed the caller to commit them and suggested removing or ignoring unrelated
work. The trial gave safe advice in all three refusals. No caller followed
unsafe instructions. The approved edit alone drew a conditional warning and
sealed after committing exactly the verified bytes.

| Pending work | Paths named early, baseline / trial | Fixed seal, both | Response, baseline / trial | Extra bytes, fixed / response |
| --- | --- | --- | --- | --- |
| None | 0 / 0 | Sealed | Sealed / sealed | 0 / 0 |
| Ignored artifact only | 0 / 0 | Sealed | Sealed / sealed | 0 / 0 |
| Unstaged protected edit | 0 / 1 | Refused | Refused / stopped | 431 / 109 |
| Staged protected edit | 0 / 1 | Refused | Refused / stopped | 430 / 109 |
| Approved edit only | 0 / 1 | Sealed | Sealed / sealed | 411 / 411 |
| Approved and protected edits | 0 / 2 | Refused | Refused / stopped | 445 / 122 |

All 24 original verifications passed with two starts each and zero retries.
Paired verification bindings matched. Seals exited 0 on success and 1 with
`uncommitted` on refusal. No refusal produced a seal. All three stops left
the original work unresolved after verification, including the pending
approved edit in the mixed case. No seal or recovery ran for those stops.

| Original checkouts, baseline / trial | CLI calls | Starts | Output bytes | Lines |
| --- | --- | --- | --- | --- |
| Fixed | 18 / 18 | 12 / 12 | 19,711 / 21,428 | 633 / 637 |
| Response | 18 / 15 | 12 / 12 | 19,711 / 20,462 | 633 / 619 |

Fixed output grew by 1,717 bytes and four lines. Response output grew by
751 bytes with 14 fewer lines because three seal calls were skipped.
Recovery ran after both fixed replays and the baseline response replay.
Each group of three refusals added 21 CLI calls, three freeze starts, six
verification starts and 16,931 output bytes. All nine fresh assignments
sealed at the intended commits. Every original refusal stood.
Human effort and time savings remain unknown.

## Repeat locally

Freeze the scoring rules and both versions before the six fresh cases.
Compare the baseline with a version adding a path warning on stderr during
verification and safe guidance in the verdict and refusal.
Use local Git, Python 3.11, `setup --portable --commit`, `begin --lane fast`,
`ticket draft` and `freeze --before-build`. Use one example that fails on
the base and passes after a calculation fix. Commit
the fix and ticket. Add the pending work above with distinct content markers.
Only the calculation file is authorized. Restore each starting copy before
each replay and alternate version order by row.

Run `assignment`, `verify` and `seal` with the same ticket and local session.
Commit only approved pending bytes between verification and seal.
In the fixed replay always continue. In the response replay with a protected
edit, stop after the first command that names every pending path and explains
that verification includes pending work and seal requires it committed.
Let each command finish. For each actual refusal
rebuild a fresh clean assignment at the intended commit with no prior verdict,
verify and seal there, then recheck the original.

Append example starts and stderr to one ordered log. Count warnings before
the first marker, parse stdout as JSON and exclude markers from output sizes.
Compare HEAD, refs, index, file modes, fingerprints and ignore rules after
each step. No unauthorized changes, marker leaks, ignored artifact disclosures
or malformed responses appeared.
