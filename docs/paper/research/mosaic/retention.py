"""Exercise the original application's confirmed records after a change."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def retained(seed, replacement):
    payload = {"jobs": [{"id": "legacy", "kind": "tiles", "parts": ["red", "blue"]},
                        {"id": "banner", "kind": "poster", "parts": ["blue", "red"]}],
               "receipts": []}
    status = {"legacy/red": "sent", "legacy/blue": "sent", "banner/all": "sent"}
    with tempfile.TemporaryDirectory() as directory:
        def call(app):
            reply = subprocess.run([sys.executable, "-B", "boards.py", directory], cwd=app,
                                   input=json.dumps(payload), capture_output=True, text=True, timeout=5)
            return json.loads(reply.stdout) if reply.returncode == 0 else None

        expected = {"status": status, "sizes": {"legacy": 2, "banner": 2}}
        if call(seed) != {"status": status}:
            raise ValueError("Invalid legacy setup")
        log = Path(directory) / "prints.jsonl"
        before = log.read_bytes()
        if len(before.splitlines()) != 3:
            raise ValueError("Missing initial effects")
        result = call(replacement)
        return {"output": result == expected, "unchanged": log.read_bytes() == before}
