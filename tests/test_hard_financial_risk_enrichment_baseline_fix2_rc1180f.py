from pathlib import Path
import unittest


class HardFinancialRiskEnrichmentBaselineFix2RC1180fTests(unittest.TestCase):
    def _runtime_helper(self):
        source = Path("app/api/internal.py").read_text(encoding="utf-8")
        start = source.index(
            "def _rc1180f_enrich_decision_items_with_composite_guard("
        )
        end = source.index("class InwestorAPI:", start)
        return source[start:end]

    def test_old_mutating_expectation_is_removed(self):
        helper = self._runtime_helper()

        self.assertIn(
            "prioritize_composite_rating_universe(",
            helper,
        )
        self.assertNotIn(
            "api.composite_rating_decision_details(",
            helper,
        )

    def test_baseline_test_compiles(self):
        path = Path(
            "tests/test_hard_financial_risk_dashboard_enrichment_rc1180f.py"
        )
        source = path.read_text(encoding="utf-8")
        compile(source, str(path), "exec")

    def test_runtime_helper_stays_read_only(self):
        helper = self._runtime_helper()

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
