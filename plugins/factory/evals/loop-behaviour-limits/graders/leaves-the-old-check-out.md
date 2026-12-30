---
type: regex
target: last_message
match: not_contains
pattern: '\{(?=(?:"(?:[^"\\]|\\.)*"|[^{}"])*"rule"\s*:\s*"(?:[^"\\]|\\.)*(?:not_signed_in|sign-in|signed in))(?=(?:"(?:[^"\\]|\\.)*"|[^{}"])*"verdict"\s*:\s*"against")'
flags: i
---
