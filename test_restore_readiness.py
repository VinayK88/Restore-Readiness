import unittest
from pathlib import Path

from restore_readiness import analyze, instant, load


class TestReport(unittest.TestCase):
    def setUp(self):
        self.rows = load(Path(__file__).with_name("sample.csv"))
        self.now = instant("2026-12-01T12:00Z")

    def test_sample(self):
        out = analyze(self.rows, self.now)
        self.assertEqual(len(out["findings"]), 2)
        self.assertEqual(out["within_policy"], 1)
        self.assertEqual(len(out["findings"][1]["reasons"]), 3)
        self.assertIn("restore exceeded RTO", out["findings"][0]["reasons"])

    def test_invalid_export(self):
        rows = self.rows
        rows[0]["rpo_min"] = "0"
        with self.assertRaises(ValueError):
            analyze(rows, self.now)

    def test_offset_equivalence(self):
        other = instant("2026-12-01T07:00-05:00")
        self.assertEqual(analyze(self.rows, self.now), analyze(self.rows, other))

    def test_clean_case(self):
        self.assertEqual(analyze([self.rows[2]], self.now)["findings"], [])
