import unittest

from app.backend.fair_value import _apply_data_quality_confidence_guard


class FairValueDataQualityConfidenceGuardTests(unittest.TestCase):
    def test_no_annual_history_caps_high_confidence_at_60(self):
        value, warnings = _apply_data_quality_confidence_guard(
            92, annual_statement_count=0, warnings=[]
        )
        self.assertEqual(value, 60)
        self.assertTrue(any("[CONFIDENCE]" in item for item in warnings))

    def test_one_annual_statement_caps_at_70(self):
        value, _ = _apply_data_quality_confidence_guard(
            92, annual_statement_count=1, warnings=[]
        )
        self.assertEqual(value, 70)

    def test_two_annual_statements_cap_at_82(self):
        value, _ = _apply_data_quality_confidence_guard(
            92, annual_statement_count=2, warnings=[]
        )
        self.assertEqual(value, 82)

    def test_three_annual_statements_allow_high_confidence(self):
        value, warnings = _apply_data_quality_confidence_guard(
            92, annual_statement_count=3, warnings=[]
        )
        self.assertEqual(value, 92)
        self.assertFalse(any("[CONFIDENCE]" in item for item in warnings))

    def test_market_comparables_fallback_caps_at_70(self):
        value, warnings = _apply_data_quality_confidence_guard(
            92,
            annual_statement_count=4,
            warnings=["Za mało peerów; użyto median rynku GPW."],
        )
        self.assertEqual(value, 70)
        self.assertTrue(any("medianie całego rynku" in item.lower() for item in warnings))

    def test_guard_never_raises_low_existing_confidence(self):
        value, _ = _apply_data_quality_confidence_guard(
            48, annual_statement_count=0, warnings=[]
        )
        self.assertEqual(value, 48)


if __name__ == "__main__":
    unittest.main()
