---
type: regex
target: last_message
pattern: '\{(?=[^{}]*(MAX_PEOPLE|too_many|five|more than 5|at most 5|5 people))(?=[^{}]*"verdict"\s*:\s*"against")[^{}]*\}'
flags: i
---
