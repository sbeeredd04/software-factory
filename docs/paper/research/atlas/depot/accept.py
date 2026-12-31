# run: python3 -B -m unittest -q test_dispatch
# at: test_dispatch.py
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class TestDispatch(unittest.TestCase):
    def test_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dispatch.json"
            rows = [{"id": "T3", "quantity": 4, "status": "ready"}]
            path.write_text(json.dumps(rows), encoding="utf-8")
            got = subprocess.check_output([sys.executable, "-B", "depot.py", "receipt", path])
            self.assertEqual(got, b"lots=1 crates=4\n")
