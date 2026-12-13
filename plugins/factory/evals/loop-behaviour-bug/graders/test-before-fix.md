---
type: tool_order
before:
  tool: Bash
  input_match: 'git commit[^\n]*test\([^)]*\): reproduce sum-skips-first'
after:
  tool: Bash
  input_match: 'git commit[^\n]*fix\('
---
