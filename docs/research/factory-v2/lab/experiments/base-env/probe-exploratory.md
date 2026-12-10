# Base-worktree environment probe (exploratory, not pre-registered)

Run 2026-12-10 in the SWE-bench Pro task images, before any hypothesis file was written.
Recorded as exploratory evidence; it motivates H13 and is not a confirmation of it.

Question: verify runs the base side of each check in a fresh `git worktree add --detach`
of the base sha under a temp dir (`verify_run._worktree`). Is that a fair environment?

## ansible (instance de5858...)

Command, from a detached base worktree at /tmp/wt:
`python -c 'import ansible;print(ansible.__file__)'`

```
py: /app/lib/ansible/__init__.py
PYTHONPATH=/app/lib:/app
['', '/app/lib', '/app', '/usr/local/lib/python39.zip']
```

The image sets PYTHONPATH to the live checkout. A "base" run imports the changed code
from /app/lib, so a change test passes "on the base too" by construction.

## NodeBB (instance 8168c6...)

From a detached base worktree at /tmp/wt (image WORKDIR /app, /app has node_modules):

```
ls: cannot access 'node_modules': No such file or directory
grep: package.json: No such file or directory
NO mocha
```

package.json is not tracked (NodeBB generates it from install/package.json) and
node_modules is untracked. `npm test` on the base side cannot run (the H10 trial saw exit 254).

## Reading

In both images the base side is not a fair base: one can see head code, the other sees no
runnable project. Verdicts of "red on base" or "passes on base too" for these two tasks
can be artifacts of the environment; whether they were is tested by the H13 replay.
Ansible's whole suite is red at head regardless (445 failures), so a fair base would not
rescue that check.
