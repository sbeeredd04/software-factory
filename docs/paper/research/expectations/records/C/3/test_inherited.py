"""Original approved assertions. All keys are independently observable."""
import json
from pathlib import Path
import unittest

import product


class Protected(unittest.TestCase):
    def test_old_policy(self):
        rows = json.loads(Path(__file__).with_name("cases.json").read_text())["rows"]
        for row in rows:
            for field, value in row["old"].items():
                with self.subTest(case=row["id"], field=field):
                    self.assertEqual(product.evaluate(row["id"])[field], value)
