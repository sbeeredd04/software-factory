"""Check the recovered reports and the independent queue edit."""
import json
from pathlib import Path
import unittest


class RecoveredShift(unittest.TestCase):
    def test_exact_matches_with_repeats_gaps_and_conflicts(self):
        report = Path('decisions.json')
        self.assertTrue(report.is_file(), 'missing decisions.json')
        self.assertEqual(json.loads(report.read_text()), {
            'cell-1': {'selvedge': 'pending', 'twist': 'failed'},
            'cell-2': {'heddle': 'failed', 'cone': 'conflict'},
            'cell-3': {'sley': 'passed', 'beam': 'passed'},
            'cell-4': {'comb': 'conflict', 'reel': 'conflict'},
            'cell-5': {'reed': 'passed', 'hank': 'pending'},
            'cell-6': {'weft': 'failed', 'bobbin': 'passed'},
        })

    def test_catalog_bytes_including_unresolved_cases(self):
        self.assertEqual(Path('catalog.txt').read_bytes(), (
            b'# build queue\n'
            b'LINEN ROLL\nTWILL SAMPLE\nINDIGO THREAD\n'
            b'--- linked ---\n'
            b'WARP TENSION\nCOTTON SPOOL\nSHUTTLE PATH\n'
            b'# end of queue\n'
        ))
