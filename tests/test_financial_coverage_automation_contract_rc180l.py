from pathlib import Path
import unittest


class FinancialCoverageAutomationContractTests(unittest.TestCase):
    def test_backend_contract_contains_progress_and_cooldown(self):
        service = Path("app/backend/financial_statements.py").read_text(encoding="utf-8")
        schema = Path("app/backend/schemas.py").read_text(encoding="utf-8")
        route = Path("app/backend/routes/market_intelligence.py").read_text(encoding="utf-8")
        internal = Path("app/api/internal.py").read_text(encoding="utf-8")
        for token in ("covered_targets", "coverage_pct", "recently_checked", "retry_deferred", "completed_targets"):
            self.assertIn(token, service)
            self.assertIn(token, schema)
        self.assertIn("skip_recent_hours", route)
        self.assertIn("skip_recent_hours", internal)

    def test_automation_has_no_order_submission_or_score_mutation(self):
        frontend = Path("app/frontend/app.js").read_text(encoding="utf-8")
        service = Path("app/backend/financial_statements.py").read_text(encoding="utf-8")
        block = frontend[frontend.index("async function fillCompositeFinancialCoverage"):frontend.index("function initCompositeFinancialCoverage")]
        self.assertNotIn("createOrder", block)
        self.assertNotIn("executeOrder", block)
        self.assertNotIn("submitOrder", block)
        self.assertNotIn("composite_score", service)
        self.assertNotIn("rating_weights", service)


if __name__ == "__main__":
    unittest.main()
