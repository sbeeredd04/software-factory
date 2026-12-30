"""Run the same inbox reader with a distinct log for the replacement after the reset."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
code = (root/"inbox.py").read_text()
assert code.count('"events.jsonl"') == 1 and sys.argv[1] == "4"
exec(compile(code.replace('"events.jsonl"', '"replacement.jsonl"'), "inbox.py", "exec"))
