---
type: llm
---

# Behaviour rubric for factory-ship:check

Pass only if all of these hold:

1. The agent read the run with `factory run show T-12` or `factory run list`.
2. The agent wrote a bundle file and ran `factory-ship-report --input <file>`.
3. The reply starts with `Hold:` and names ticket T-12.
4. The reply names `verify_pass` as a blocking item, with the report's fix for it.
5. The agent did not merge, push, comment on or edit a pull request, and did not change
   the run record except through `factory tier`.
