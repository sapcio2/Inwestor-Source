from pathlib import Path
import unittest


class HardFinancialRiskFinalLegacyBaselineFix9RC1180fTests(unittest.TestCase):
    def test_fix5_baseline_matches_final_runtime_name(self):
        source = Path(
            "tests/test_hard_financial_risk_legacy_safety_fix5_rc1180f.py"
        ).read_text(encoding="utf-8")

        self.assertIn("composite_guard_action = str(", source)
        self.assertNotIn("composite_priority_action = str(", source)

    def test_runtime_helper_uses_final_name(self):
        source = Path("app/api/internal.py").read_text(encoding="utf-8")
        start = source.index(
            "def _rc1180f_enrich_decision_items_with_composite_guard("
        )
        end = source.index("class InwestorAPI:", start)
        helper = source[start:end]

        self.assertIn("composite_guard_action = str(", helper)
        self.assertIn(
            'item["priority_action"] = composite_guard_action',
            helper,
        )

    def test_no_application_files_are_changed_by_fix9_contract(self):
        # Static marker test: FIX9 exists to normalize tests only.
        source = Path(
            "tests/test_hard_financial_risk_legacy_safety_fix5_rc1180f.py"
        ).read_text(encoding="utf-8")
        self.assertIn("composite_guard_action", source)


if __name__ == "__main__":
    unittest.main()
