import json
import os
import unittest
from tools.audit.build_intelligence import build_intelligence, ROOT


class TestTitanIntelligence(unittest.TestCase):
    def test_reconciled_metrics_and_exhibitions(self):
        intel, bridge = build_intelligence(ROOT)
        rec = intel["reconciled"]
        self.assertEqual(rec["catalogedSpecimens"], 356)
        self.assertEqual(rec["coins"] + rec["tokens"], 356)
        self.assertEqual(rec["countries"], 55)
        self.assertEqual(rec["albumVolumes"], 33)
        self.assertEqual(rec["albumSlotsFilled"], 917)
        self.assertGreaterEqual(rec["photosLive"], 324)
        self.assertEqual(len(rec["truthContradictions"]), 0)
        self.assertEqual(rec["photographedSpecimens"] + rec["reshootNeeded"], 356)
        self.assertEqual(rec["factsCited"] + rec["factsUncovered"], rec["factsTotal"])

        # Contributor audit flags gemini-api >70% error rate
        gem_api = next(c for c in intel["contributors"] if c["actor"] == "gemini-api")
        self.assertEqual(gem_api["status"], "quarantine_recommended")
        self.assertGreater(gem_api["wrongPct"], 70.0)

        # Every exhibition has real photographed specimens with existing IDs in index.json
        with open(os.path.join(ROOT, "data/index.json"), encoding="utf-8") as f:
            idx = json.load(f)
        valid_ids = {c["scan"] for c in idx["flips"] if c.get("thumb")}
        self.assertEqual(len(intel["exhibitions"]), 6)
        for ex in intel["exhibitions"]:
            self.assertGreaterEqual(len(ex["specimens"]), 6, f"exhibition {ex['id']} too small")
            for sp in ex["specimens"]:
                self.assertIn(sp["id"], valid_ids)
                self.assertTrue(sp["thumb"])

        # Bridge schema matches Prometheus Hub contract without literal $ signs in note
        self.assertNotIn("$", bridge["valuation"]["note"])
        self.assertEqual(bridge["metrics"]["specimens"], 356)

    def test_webgl_plate_disposal_and_spatial_cleanup_present(self):
        with open(os.path.join(ROOT, "wings/plate.js"), encoding="utf-8") as f:
            plate_js = f.read()
        with open(os.path.join(ROOT, "spatial.js"), encoding="utf-8") as f:
            spatial_js = f.read()
        self.assertIn("deleteTexture", plate_js)
        self.assertIn("removeEventListener", spatial_js)


if __name__ == "__main__":
    unittest.main()
