# Proposal: verify time on a tight spec (SPINE AD-9)

Status: proposed 2026-12-05 for the owner; nothing implemented. Three changes, each its own
decision, and one change not proposed, with the reason. They follow
[ad9-per-test-whole-base.md](ad9-per-test-whole-base.md): under that rule the base run of a red
suite can name a regression, so dropping it is no longer free.

## What verify costs today

- **lab1-smoke, flipt c172805.** The factory trial took 1031 s against baseline's 249 s. Verify
  took 751 s of it. The change test discriminated in seconds; the rest was `go test ./...` on the
  change and on the base, red on both, `inconclusive`.
- **lab2-brief, ten tasks.** From step gaps, verify took 3255 of 6871 s of factory agent time
  (47%), 1414 s of that on repeat calls. qutebrowser c09e alone took 1435 s and 1405 s, a whole
  `python3 -m pytest -q` on each side each time.
- **Null-change probe, flipt (Go).** A comment appended to one file, committed, then verified
  three times with kernel 83a6e18 in the task image (1 CPU, 4 GB, amd64 emulation). Verify took
  1061, 139 and 165 s. The change run took 923 s cold, then 14 and 18 s. The base run took 137,
  124 and 147 s every time. From the second call on, the base run is 89% of verify. Two calls with f41253d, whose base side
  adds `-v`, gave the same shape: 945 s (change 824, base 121), then 153 s (change 19, base 134).
- **Why the base side never warms.** On the second and third calls the change side reused Go's
  test cache (19 of 19 passing packages `(cached)`); the base side never did (0 of 19). The base
  runs in a new temporary worktree each call (`tempfile.mkdtemp`,
  [verify_run.py:114](../../../../../plugins/factory/factory_cli/verify_run.py)), and `go test`
  reuses a result only for "the same test binary" (`go help test`), which records absolute file
  paths unless built with `-trimpath` (`go help build`).
- **Null-change probe, qutebrowser (pytest).** The same probe with kernel 83a6e18 on qutebrowser c09e
  (pytest 6.2.2, 1 CPU, 4 GB). Verify took 1401, 1395 and 1396 s; each side took 697 to 701 s
  on every call, since pytest keeps no result cache. In this image the suite stops partway
  through the end2end tests without printing a summary, on both sides, so the reader placed
  nothing and the test check was `inconclusive` each time; the probe therefore gives no
  null-change count for the per-test path on pytest. The third call ran both sides, then exited 1
  with no verdict. It started 47 minutes after `begin` and ended at 70, past the run's 60-minute
  lease (`lease_minutes` in
  [defaults.toml](../../../../../plugins/factory/defaults.toml)). Verify checks the lease again
  when it writes the verdict, so the write failed and 23 minutes of runs were lost. The probe did
  not keep the error payload; a 75-second verify on a one-minute lease reproduces it, ending in
  `lease_expired` with exit 1. No bench trial hit this: in lab1-smoke and lab2-brief the word
  appears only in the skill's rule text.
- **The Go change test since 29ac393.** Each narrowed package also runs whole on the change, once
  per verify, with `-count=1`; a clean base checkout and one more package run follow only when that
  run fails. This is not measured on flipt yet.
- **Background waits are gone.** In r1, 13 of 51 factory trials had a verify call move to the
  background and waited on it in 600-second loops. With the bench env fix, lab1-smoke (9 trials)
  and lab2-brief (10) had none.

## 1. Cache the base run per ticket

**Rule.** A completed base run of a configured command is stored under `.factory/cache/`
(already git-ignored by setup), keyed by ticket, `base_sha`, the command and the kernel version.
A later verify of the same ticket reuses it instead of running the base again. A timeout or an
error is never stored. `factory setup`, a change to the checks and closing the ticket clear it.

**Why per ticket.** The base run depends on what git does not hold: installed packages, the module
cache, the toolchain. Within one ticket those rarely move, and every repeat seen so far was inside
one ticket.

**What it changes.** No verdict rule. Each verify still compares the change with one base run;
repeats reuse the first one instead of drawing a new one. A test that is flaky on the base is
judged against the same sample every time, so it is explained (or blamed) consistently rather than
at random.

**Saving.** The base share of every repeat call. flipt: 124 to 147 s of a 139 to 165 s call, so a
repeat falls to the change run, 14 to 18 s. qutebrowser: a repeat falls from about 1400 s to the change run, about 700 s. In lab2-brief, repeat calls were 1414 s.

**A cheaper variant for Go only.** A fixed base worktree path per `base_sha` would let Go's own
test cache serve the base side. It covers only Go and only packages that passed (`go help cache`:
the go command "caches successful package test results"), and it keeps a worktree between calls.
The kernel cache covers every runner, so it is the one proposed.

## 2. Run the base suite while the agent works

**Rule.** `factory begin` knows `base_sha`. It starts the configured test on a clean base
checkout in the background and stores the result in the cache of change 1. Verify waits for it
only if it has not finished.

**What it changes.** No verdict rule; the base run moves off the critical path. It costs compute
when the change suite turns out green (the base run is then unused), and in a one-CPU container it
competes with the agent's own commands. The kernel has no background process today, so this needs
the owner's view on the CLI's process model.

**Saving.** Up to the base share of the first call. flipt: 137 of 1061 s (13%); the cold change
run (923 s) dominates the first call and prefetch does not touch it. qutebrowser: about 700 of
1400 s (50%) of the first call.

## 3. Renew the lease when verify starts

**Rule.** `factory verify` renews the caller's claim when it starts, to at least the verify
timeout plus the current lease length, so a verify that starts inside the lease can always write
its verdict.

**What it changes.** No verdict rule. Today a verify that outlives the lease runs to the end and
then loses its result; the skill tells the agent to claim again and retry once, which runs the
whole gate again. Two sessions still cannot hold one run: the renewal fails with
`claimed_by_other` as `run claim` does.

**Saving.** The whole repeat after a lost verdict: about 1400 s on qutebrowser.

## Not proposed: scoping the configured Go test

An earlier draft proposed running `go test` in the fast lane only on the changed packages and the
module packages that import them. The flipt probe shows Go already does this on the change side:
a package's test result is reused unless its test binary changed, and a binary changes when the
package or anything it imports changes. With a warm cache the whole `go test ./...` on the change
took 14 to 18 s. A scope rule would narrow the regression net (run-time dependencies a static
import graph misses) to save those seconds. pytest has no such cache, and there is no sound static
map from a change to its tests, so pytest keeps the whole suite too.

## Owner decisions

1. Accept the per-ticket base cache (change 1).
2. Whether the kernel may start a background base run at `begin` (change 2).
3. Renew the lease when verify starts (change 3).
4. A verify deadline is not proposed: with the env fix there were no background waits in 19
   trials. It comes back if a run shows one.
