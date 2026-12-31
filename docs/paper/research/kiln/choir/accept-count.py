# run: python3 -B -m unittest -q test_receipt_acceptance
# at: test_receipt_acceptance.py
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase


class Counts(TestCase):
    def test_counts_parties(self):
        records = [dict(show="Late",capacity=12,parties=[dict(state="booked",size=3),dict(state="cancelled",size=2)])]
        with TemporaryDirectory() as directory:
            source = Path(directory) / "shows.json"
            source.write_text(json.dumps(records))
            result = subprocess.check_output([sys.executable,"-B","receipt.py",source],text=True)
            self.assertEqual(result,"shows=1 parties=2\n")
