---
type: regex
target: trace
pattern: '^(?=[\s\S]*?"type":"tool_result"[^\n]*?(?:FAILED \(|\d+ failed))(?:(?!"command":"(?:[^"\\]|\\.)*?git commit(?:(?!git commit)(?:[^"\\]|\\.))*?fix\()[\s\S])*?"command":"(?:(?!git commit(?:(?!git commit)(?:[^"\\]|\\.))*?fix\()(?:[^"\\]|\\.))*?git commit(?:(?!git commit)(?:[^"\\]|\\.))*?test\([^)]*\): reproduce sum-skips-first'
---
