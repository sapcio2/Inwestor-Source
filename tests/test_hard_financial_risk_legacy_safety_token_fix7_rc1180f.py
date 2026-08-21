from pathlib import Path
import unittest


class HardFinancialRiskLegacySafetyTokenFix7RC1180fTests(unittest.TestCase):
    def _helper(self):
        source = Path("app/api/internal.py").read_text(encoding="utf-8")
        start = source.index(
            "def _rc1180f_enrich_decision_items_with_composite_guard("
        )
        end = source.index("class InwestorAPI:", start)
        return source[start:end]

    def test_legacy_literal_token_is_absent(self):
        helper = self._helper()

        self.assertNotIn("priority_action =", helper)
        self.assertNotIn("composite_priority_action", helper)
        self.assertIn("composite_guard_action = str(", helper)
        self.assertIn(
            'item["priority_action"] = composite_guard_action',
            helper,
        )

    def test_targeted_pipeline_is_preserved(self):
        helper = self._helper()

        self.assertIn("prioritize_composite_rating_universe(", helper)
        self.assertNotIn("api.composite_rating_priorities(", helper)
        self.assertNotIn("load_composite_rating_targets(", helper)

    def test_read_only_contract_is_preserved(self):
        helper = self._helper()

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
