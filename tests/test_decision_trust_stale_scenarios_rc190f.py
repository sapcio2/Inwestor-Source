import unittest
from datetime import datetime, timedelta, timezone

from app.backend.decision_freshness import evaluate_decision_freshness
from app.backend.decision_refresh_guidance import build_decision_refresh_guidance
from app.backend.decision_trust_guard import evaluate_decision_trust_guard


class DecisionTrustStaleScenariosRC190FTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 8, 9, 12, 0, tzinfo=timezone.utc)
        self.fresh_quote = (self.now - timedelta(hours=12)).isoformat()
        self.fresh_fundamentals = (self.now - timedelta(days=10)).isoformat()
        self.fresh_fair_value = (self.now - timedelta(days=5)).isoformat()

    def _pipeline(self, *, quote=None, fundamentals=None, fair_value=None):
        freshness = evaluate_decision_freshness(
            quote_time=self.fresh_quote if quote is None else quote,
            fundamentals_updated_at=self.fresh_fundamentals if fundamentals is None else fundamentals,
            fair_value_created_at=self.fresh_fair_value if fair_value is None else fair_value,
            now=self.now,
        )
        trust = evaluate_decision_trust_guard(
            freshness_status=freshness["decision_freshness_status"],
            freshness_summary=freshness["decision_freshness_summary"],
            freshness_recheck_required=freshness["decision_freshness_recheck_required"],
        )
        guidance = build_decision_refresh_guidance(
            freshness_sources=freshness["decision_freshness_sources"],
            trust_status=trust["decision_trust_status"],
        )
        return freshness, trust, guidance

    def test_fresh_pipeline_is_trusted_without_actions(self):
        freshness, trust, guidance = self._pipeline()
        self.assertEqual("FRESH", freshness["decision_freshness_status"])
        self.assertEqual("TRUSTED", trust["decision_trust_status"])
        self.assertEqual("DECYZJA AKTUALNA", trust["decision_trust_label"])
        self.assertEqual("READY", guidance["decision_refresh_status"])
        self.assertEqual([], guidance["decision_refresh_actions"])

    def test_stale_quote_requires_market_refresh_and_recheck(self):
        freshness, trust, guidance = self._pipeline(
            quote=(self.now - timedelta(days=9)).isoformat(),
        )
        self.assertEqual("STALE", freshness["decision_freshness_status"])
        self.assertEqual("RECHECK_REQUIRED", trust["decision_trust_status"])
        self.assertFalse(trust["decision_trusted_for_action"])
        self.assertEqual("REFRESH_REQUIRED", guidance["decision_refresh_status"])
        self.assertEqual(["REFRESH_MARKET_DATA"], [x["code"] for x in guidance["decision_refresh_actions"]])

    def test_partial_fundamentals_requires_verification_action(self):
        freshness, trust, guidance = self._pipeline(fundamentals="")
        self.assertEqual("PARTIAL", freshness["decision_freshness_status"])
        self.assertEqual("LIMITED", trust["decision_trust_status"])
        self.assertEqual("VERIFY_REQUIRED", guidance["decision_refresh_status"])
        self.assertIn("REFRESH_FUNDAMENTALS", [x["code"] for x in guidance["decision_refresh_actions"]])

    def test_aging_fair_value_recommends_refresh_without_hard_block(self):
        freshness, trust, guidance = self._pipeline(
            fair_value=(self.now - timedelta(days=60)).isoformat(),
        )
        self.assertEqual("AGING", freshness["decision_freshness_status"])
        self.assertEqual("CAUTION", trust["decision_trust_status"])
        self.assertTrue(trust["decision_trusted_for_action"])
        self.assertEqual("REFRESH_RECOMMENDED", guidance["decision_refresh_status"])
        self.assertIn("RECALCULATE_FAIR_VALUE", [x["code"] for x in guidance["decision_refresh_actions"]])

    def test_multiple_stale_sources_produce_deduplicated_actions(self):
        freshness, trust, guidance = self._pipeline(
            quote=(self.now - timedelta(days=10)).isoformat(),
            fundamentals=(self.now - timedelta(days=130)).isoformat(),
            fair_value=(self.now - timedelta(days=130)).isoformat(),
        )
        self.assertEqual("STALE", freshness["decision_freshness_status"])
        self.assertEqual("RECHECK_REQUIRED", trust["decision_trust_status"])
        self.assertEqual(
            ["REFRESH_MARKET_DATA", "REFRESH_FUNDAMENTALS", "RECALCULATE_FAIR_VALUE"],
            [x["code"] for x in guidance["decision_refresh_actions"]],
        )


if __name__ == "__main__":
    unittest.main()
