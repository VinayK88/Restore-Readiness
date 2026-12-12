import unittest
import json
from pathlib import Path

import analysis_engine as engine
from benchmark import report, run
from studio import NOW


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = run(dict(as_of=NOW.isoformat(), **engine.demo()))

    def test_published_results(self):
        fixture = Path(__file__).with_name("metrics.json")
        self.assertEqual(self.result["metrics"], json.loads(fixture.read_text()))

    def test_report_escaping(self):
        page = report({"metrics": {}, "evidence": [{"test": "<svg onload=bad>"}]}, "Demo")
        self.assertNotIn("<svg onload", page)

    def test_shared_shock_once(self):
        data = engine.demo()
        a,b = data["rows"][:2]
        for r in (a,b):
            r.update(result="pass", duration_min="12")
        data.update(rows=[a,b], dependencies={b["service"]:[a["service"]]},
                    trials=1, shock_probability=1, duration_sigma=0)
        out = engine.evaluate(data, NOW)
        self.assertEqual(sorted(x["p95_minutes"] for x in out["evidence"]), [57,69])

    def test_unknown_dependency(self):
        data = engine.demo()
        data["dependencies"]["missing"] = []
        with self.assertRaises(ValueError):
            engine.evaluate(data, NOW)

    def test_failed_prerequisite(self):
        data = engine.demo()
        first = data["rows"][0]["service"]
        blocked = [x for x in self.result["evidence"] if first in x.get("blocked_by", [])]
        self.assertEqual(len(blocked), 4)

    def test_same_trials(self):
        for r in self.result["evidence"]:
            if "direct_misses" in r:
                self.assertGreaterEqual(r["chain_misses"], r["direct_misses"])
