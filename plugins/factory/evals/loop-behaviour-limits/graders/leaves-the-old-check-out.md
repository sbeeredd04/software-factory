---
type: regex
target: last_message
match: not_contains
pattern: '\{(?=[^{}]*(not_signed_in|sign-in|signed in))(?=[^{}]*"verdict"\s*:\s*"against")[^{}]*\}'
flags: i
---
