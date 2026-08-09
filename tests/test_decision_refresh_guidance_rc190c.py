import unittest

from app.backend.decision_refresh_guidance import build_decision_refresh_guidance


class DecisionRefreshGuidanceRC190CTests(unittest.TestCase):
    def test_stale_sources_produce_concrete_required_actions(self):
        result = build_decision_refresh_guidance(
            freshness_sources=[
                {"kind": "MARKET", "status": "STALE"},
                {"kind": "FUNDAMENTALS", "status": "FRESH"},
                {"kind": "FAIR_VALUE", "status": "STALE"},
            ],
            trust_status="RECHECK_REQUIRED",
        )
        self.assertEqual(result["decision_refresh_status"], "REFRESH_REQUIRED")
        codes = [x["code"] for x in result["decision_refresh_actions"]]
        self.assertEqual(codes, ["REFRESH_MARKET_DATA", "RECALCULATE_FAIR_VALUE"])
        self.assertTrue(result["decision_refresh_recheck_after_updates"])

    def test_unknown_source_requires_verification(self):
        result = build_decision_refresh_guidance(
            freshness_sources=[{"kind": "FUNDAMENTALS", "status": "UNKNOWN"}],
            trust_status="LIMITED",
        )
        self.assertEqual(result["decision_refresh_status"], "VERIFY_REQUIRED")
        self.assertEqual(result["decision_refresh_actions"][0]["code"], "REFRESH_FUNDAMENTALS")

    def test_aging_source_is_recommended_not_blocking(self):
        result = build_decision_refresh_guidance(
            freshness_sources=[{"kind": "MARKET", "status": "AGING"}],
            trust_status="CAUTION",
        )
        self.assertEqual(result["decision_refresh_status"], "REFRESH_RECOMMENDED")

    def test_all_fresh_is_ready_without_actions(self):
        result = build_decision_refresh_guidance(
            freshness_sources=[
                {"kind": "MARKET", "status": "FRESH"},
                {"kind": "FUNDAMENTALS", "status": "FRESH"},
                {"kind": "FAIR_VALUE", "status": "FRESH"},
            ],
            trust_status="TRUSTED",
        )
        self.assertEqual(result["decision_refresh_status"], "READY")
        self.assertEqual(result["decision_refresh_actions"], [])
        self.assertFalse(result["decision_refresh_recheck_after_updates"])


if __name__ == "__main__":
    unittest.main()
