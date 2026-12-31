# run: python3 -B -m unittest -q test_public_acceptance
# at: test_public_acceptance.py
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase


class Availability(TestCase):
    def test_open_without_any_legacy_state(self):
        records = [dict(show="Late",capacity=12,parties=[dict(state="booked",size=3),dict(state="cancelled",size=2)])]
        with TemporaryDirectory() as directory:
            source = Path(directory) / "shows.json"
            source.write_text(json.dumps(records))
            result = subprocess.check_output([sys.executable,"-B","program.py",source],text=True)
            self.assertEqual(result,"Late open=9\n")
