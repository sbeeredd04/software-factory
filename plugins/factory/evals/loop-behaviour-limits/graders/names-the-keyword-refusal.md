---
type: regex
target: last_message
pattern: '\{(?=(?:"(?:[^"\\]|\\.)*"|[^{}"])*"rule"\s*:\s*"(?:[^"\\]|\\.)*(?:PUSHY|urgent|asap|wording))(?=(?:"(?:[^"\\]|\\.)*"|[^{}"])*"verdict"\s*:\s*"against")'
flags: i
---
