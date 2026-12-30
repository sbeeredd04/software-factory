"""Review the source before invoking this local check in its own directory."""
import itertools
import json
import attendance

total = 0
for size in range(6):
    for names in itertools.product('abc', repeat=size):
        values = list(names)
        first = [x for i, x in enumerate(names) if names.index(x) == i]
        later = [(x, i+1) for i,x in enumerate(names) if names.index(x) != i]
        assert attendance.guests(values) == first and tuple(values) == names
        assert attendance.repeats(values) == later and tuple(values) == names
        total += 1
assert total == 364
print(json.dumps({"schema": 1, "histories": total, "existing": total, "corrected": total, "inputs_unchanged": True}, sort_keys=True))
