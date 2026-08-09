import unittest
from datetime import datetime, timedelta, timezone

from app.backend.decision_freshness import evaluate_decision_freshness


class DecisionFreshnessRC190ATests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 8, 9, 12, 0, tzinfo=timezone.utc)

    def test_all_sources_fresh(self):
        result = evaluate_decision_freshness(
            quote_time=(self.now - timedelta(hours=24)).isoformat(),
            fundamentals_updated_at=(self.now - timedelta(days=10)).isoformat(),
            fair_value_created_at=(self.now - timedelta(days=5)).isoformat(),
            now=self.now,
        )
        self.assertEqual(result["decision_freshness_status"], "FRESH")
        self.assertFalse(result["decision_freshness_recheck_required"])
        self.assertEqual(len(result["decision_freshness_sources"]), 3)

    def test_stale_market_quote_requires_recheck(self):
        result = evaluate_decision_freshness(
            quote_time=(self.now - timedelta(days=9)).isoformat(),
            fundamentals_updated_at=(self.now - timedelta(days=10)).isoformat(),
            fair_value_created_at=(self.now - timedelta(days=5)).isoformat(),
            now=self.now,
        )
        self.assertEqual(result["decision_freshness_status"], "STALE")
        self.assertTrue(result["decision_freshness_recheck_required"])
        self.assertIn("Notowanie", result["decision_freshness_summary"])

    def test_missing_timestamp_is_explicit_partial(self):
        result = evaluate_decision_freshness(
            quote_time=(self.now - timedelta(hours=24)).isoformat(),
            fundamentals_updated_at="",
            fair_value_created_at=(self.now - timedelta(days=5)).isoformat(),
            now=self.now,
        )
        self.assertEqual(result["decision_freshness_status"], "PARTIAL")
        self.assertIn("Fundamenty", result["decision_freshness_summary"])

    def test_aging_is_not_hard_recheck(self):
        result = evaluate_decision_freshness(
            quote_time=(self.now - timedelta(days=4)).isoformat(),
            fundamentals_updated_at=(self.now - timedelta(days=60)).isoformat(),
            fair_value_created_at=(self.now - timedelta(days=60)).isoformat(),
            now=self.now,
        )
        self.assertEqual(result["decision_freshness_status"], "AGING")
        self.assertFalse(result["decision_freshness_recheck_required"])
