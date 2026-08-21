from pathlib import Path
import unittest


class HardFinancialRiskEnrichmentBaselineFix3RC1180fTests(unittest.TestCase):
    def test_fix2_test_checks_runtime_helper_not_its_own_source(self):
        source = Path(
            "tests/test_hard_financial_risk_enrichment_baseline_fix2_rc1180f.py"
        ).read_text(encoding="utf-8")

        self.assertIn("def _runtime_helper(self):", source)
        self.assertIn("helper = self._runtime_helper()", source)

    def test_runtime_helper_contract(self):
        source = Path("app/api/internal.py").read_text(encoding="utf-8")
        start = source.index(
            "def _rc1180f_enrich_decision_items_with_composite_guard("
        )
        end = source.index("class InwestorAPI:", start)
        helper = source[start:end]

        self.assertIn("prioritize_composite_rating_universe(", helper)
        self.assertNotIn("api.composite_rating_decision_details(", helper)


if __name__ == "__main__":
    unittest.main()
