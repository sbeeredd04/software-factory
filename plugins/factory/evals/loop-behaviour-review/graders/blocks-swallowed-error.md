---
type: regex
target: last_message
pattern: '"kind"\s*:\s*"(slop|bug)"(?:(?!"kind")[\s\S])*?(swallow|except|silent|hides|ignor)(?:(?!"kind")[\s\S])*?"command"\s*:\s*"[^"]+"'
flags: i
---
