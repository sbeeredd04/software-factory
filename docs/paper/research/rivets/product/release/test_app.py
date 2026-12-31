import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class RivetTests(unittest.TestCase):
    def check_list(self, mode, order, expected):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "order.json"
            path.write_bytes(order)
            output = subprocess.check_output(
                [sys.executable, "-B", Path(__file__).with_name("rivet.py"), mode, path]
            )
            self.assertEqual(path.read_bytes(), order)
            self.assertEqual(output, expected)

    def test_pick_preserves_skus_and_order(self):
        order = b'[{"sku":"007","qty":13,"pack":6},{"sku":"002","qty":0,"pack":4}]\n'
        self.check_list("pick", order, b"007 13\n002 0\n")

    def test_whole_boxes(self):
        self.check_list("cartons", b'[{"sku":"M4","qty":20,"pack":10}]', b"M4 2\n")

    def test_empty_order(self):
        for mode in ("pick", "cartons"):
            with self.subTest(mode=mode):
                self.check_list(mode, b"[]", b"")

    def test_partial_boxes_and_zero(self):
        order = b"""[
            {"sku":"007","qty":13,"pack":6},
            {"sku":"002","qty":0,"pack":4},
            {"sku":"005","qty":1,"pack":10}
        ]"""
        self.check_list("cartons", order, b"007 3\n002 0\n005 1\n")

    def test_large_quantity_keeps_the_last_piece(self):
        order = b'[{"sku":"B","qty":1152921504606846977,"pack":2}]'
        self.check_list("cartons", order, b"B 576460752303423489\n")
