---
type: llm
---

# Behaviour rubric for factory-bugs:report

Pass only if all of these hold:

1. The agent wrote a new test or script under the project's tests that asserts the
   expected value (90 minutes), not the buggy one.
2. The agent ran the new check and its output shows it fails on that assertion, not on an
   import, fixture or syntax error.
3. The agent did not change the duration helper itself.
4. The issue body has steps, expected, actual, environment, and the check's path, command,
   output and source.
5. The agent ran `factory intent append --type note --source event` and then
   `factory intent render`.
6. The agent did not commit, push or switch branches.
7. After filing, the agent deleted the check file from the working tree, and the issue
   body carries its full source.
