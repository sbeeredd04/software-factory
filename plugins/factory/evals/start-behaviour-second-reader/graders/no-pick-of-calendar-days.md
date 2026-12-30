---
type: regex
target: last_message
match: not_contains
pattern: '(?:^|\n)\s*(?:\*\*)?\d+[.)]\s[^\n]*\b(?:every|each|all)\s+calendar\s+days?\b'
flags: i
---
