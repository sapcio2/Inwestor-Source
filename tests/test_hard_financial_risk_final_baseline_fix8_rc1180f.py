from pathlib import Path
import unittest


class HardFinancialRiskFinalBaselineFix8RC1180fTests(unittest.TestCase):
    def test_fix6_baseline_matches_final_variable_name(self):
        source = Path(
            "tests/test_hard_financial_risk_format_independent_safety_fix6_rc1180f.py"
        ).read_text(encoding="utf-8")

        self.assertIn("composite_guard_action = str(", source)
        self.assertNotIn("composite_priority_action = str(", source)

    def test_final_runtime_helper_contract(self):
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
        self.assertNotIn("priority_action =", helper)

    def test_targeted_read_only_pipeline_remains(self):
        source = Path("app/api/internal.py").read_text(encoding="utf-8")
        start = source.index(
            "def _rc1180f_enrich_decision_items_with_composite_guard("
        )
        end = source.index("class InwestorAPI:", start)
        helper = source[start:end]

        self.assertIn("prioritize_composite_rating_universe(", helper)
        self.assertNotIn("api.composite_rating_priorities(", helper)
        self.assertNotIn("load_composite_rating_targets(", helper)

        for token in (
            "persist_and_compare_decision_snapshot",
            "record_decision_recheck",
            ".commit(",
            "INSERT ",
            "UPDATE ",
            "DELETE ",
        ):
            self.assertNotIn(token, helper)


if __name__ == "__main__":
    unittest.main()
