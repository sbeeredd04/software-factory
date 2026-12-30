# Recover a supervised local worker

Run `sstack recovery ID` in the checkout that owns the assignment. Look at
the run phase, live lease deadline and pending jobs together. A silent worker
can still be running a long test. A job receipt records what was reported.
Neither a receipt nor a quiet console proves the worker exited.

The built-in waker already handles its own launches. For other local supervisors,
a worker can opt in to early lease expiry under a stricter lifetime contract.
Use it only on a local POSIX filesystem supporting hard links and advisory file
locks. One trusted supervisor must control all writers on the claim. Every
writer must keep the same locked descriptor open until it can no longer write.
A released descriptor is evidence of that contract only. An external writer
without the descriptor, a process that closes inherited descriptors or a worker
that unlocks early can invalidate it. Leave those workers on the ordinary lease.

## Attach from the owning process

After the normal claim succeeds, use the same host session, session label and
checkout. Open the shared claim read-only. In a linked worktree the shared
runs folder belongs to the main checkout. The process below must stay alive
for the whole assignment or pass the descriptor to every writer before exiting.

```python
import fcntl
import json
import subprocess


def watch(runs_folder, ticket, session):
    lease = (runs_folder / (ticket + ".lock")).open("rb")
    try:
        fd = lease.fileno()
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        out = subprocess.check_output(
            ["sstack", "recovery", ticket, "--watch", str(fd), "--session", session],
            pass_fds=(fd,), text=True,
        )
        return lease, json.loads(out)["watch_id"]
    except BaseException:
        lease.close()
        raise
```

Keep the returned file open. When launching a writer from Python, include
`pass_fds=(lease.fileno(),)`. Never issue an explicit unlock while another
writer may still be alive. Each process closes its copy after its last write.
The operating system also closes a process's descriptors on termination.
A separate short-lived command that takes and immediately drops the lock
does not satisfy the contract.

A new claim or renewal replaces the claim file and invalidates the watch.
Attach again after renewal. The ordinary lease clock still runs. A watch
does not extend the deadline or change the host's normal takeover rules.

## Respond to the status

- **held** means a writer still holds the lock. Leave the claim alone.
- **pending_jobs** means a job's final state is unknown. Inspect that job
  before retrying. Early expiry stays disabled while the receipt is unresolved.
- **unwatched** means there is no usable proof. Keep the existing lease.
- **released** means the last descriptor closed. From the same checkout, use
  `sstack recovery ID --expire WATCH_ID` with the observed identifier. The
  kernel checks the exact claim and lock again under the record write lock.
- **expired** or **unclaimed** allows the normal `sstack run claim ID --session S`
  path, including its fuel, checkout occupancy and unattended checks.
- **idle** leaves parked and completed work alone.

Expiry changes only the lease. It never starts work, issues a verification
verdict, repeats a job, moves a branch or changes an approval. After claiming,
read the original assignment, current branch, uncommitted work and pending
jobs before the next edit. A missing witness, replacement claim or stale watch
identifier cannot end an active lease.
