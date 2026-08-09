import unittest

from app.backend.decision_trust_guard import evaluate_decision_trust_guard


class DecisionTrustGuardRC190BTests(unittest.TestCase):
    def test_fresh_is_trusted_for_action(self):
        result = evaluate_decision_trust_guard(freshness_status="FRESH")
        self.assertEqual("TRUSTED", result["decision_trust_status"])
        self.assertTrue(result["decision_trusted_for_action"])
        self.assertEqual("NO_FRESHNESS_BLOCK", result["decision_trust_action"])

    def test_stale_requires_refresh_without_changing_decision(self):
        result = evaluate_decision_trust_guard(
            freshness_status="STALE",
            freshness_summary="Odśwież przed decyzją: Notowanie.",
            freshness_recheck_required=True,
        )
        self.assertEqual("RECHECK_REQUIRED", result["decision_trust_status"])
        self.assertFalse(result["decision_trusted_for_action"])
        self.assertEqual("REFRESH_BEFORE_ACTION", result["decision_trust_action"])
        self.assertTrue(result["decision_trust_reasons"])

    def test_partial_is_limited(self):
        result = evaluate_decision_trust_guard(freshness_status="PARTIAL")
        self.assertEqual("LIMITED", result["decision_trust_status"])
        self.assertFalse(result["decision_trusted_for_action"])

    def test_aging_allows_action_with_caution(self):
        result = evaluate_decision_trust_guard(freshness_status="AGING")
        self.assertEqual("CAUTION", result["decision_trust_status"])
        self.assertTrue(result["decision_trusted_for_action"])
