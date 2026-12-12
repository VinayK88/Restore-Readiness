import json
import unittest

from case_study import ROOT, evaluate_fixture


class CaseTest(unittest.TestCase):
    def test_decision(self):
        policy = json.loads((ROOT / "case.json").read_text())
        result = evaluate_fixture(policy)
        rows = result["evidence"]
        item = next(x for x in rows if x["service"] == "check-in")
        self.assertEqual(item["p95_minutes"], 55)
        self.assertEqual((item["direct_misses"], item["chain_misses"]), (0, 1))
