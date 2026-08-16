from pathlib import Path
import unittest


class WebPortfolioSimulatorBeforeAfterContractRC1170bTests(unittest.TestCase):
    def test_html_exposes_before_after_and_changes_sections(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")

        for marker in (
            'id="simulator-comparison-body"',
            'id="simulator-changes-body"',
            "Portfel przed → po",
            "Gotówka do scenariusza PLN",
            'id="simulator-cash-hint"',
        ):
            self.assertIn(marker, html)

    def test_frontend_uses_private_context_as_default_cash(self):
        js = Path(
            "app/frontend/portfolio_simulator.js"
        ).read_text(encoding="utf-8")

        self.assertIn("data?.context || {}", js)
        self.assertIn("context.available_cash_pln", js)
        self.assertIn("renderComparison(result)", js)
        self.assertIn("renderChanges(result)", js)
        self.assertIn("result?.comparison || {}", js)
        self.assertIn("result?.changes", js)

    def test_enhanced_view_keeps_rc1170a_result_field_compatibility(self):
        js = Path(
            "app/frontend/portfolio_simulator.js"
        ).read_text(encoding="utf-8")

        for marker in (
            "projected_total_pln",
            "cash_after_pln",
            "realized_pln",
            "top3_pct",
            "top5_pct",
            "TOP 5 koncentracja",
        ):
            self.assertIn(marker, js)

    def test_feasibility_panel_is_rendered_from_backend_contract(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        js = Path(
            "app/frontend/portfolio_simulator.js"
        ).read_text(encoding="utf-8")

        for marker in (
            'id="simulator-feasibility"',
            'id="simulator-feasibility-budget"',
            'id="simulator-feasibility-shortfall"',
            'id="simulator-feasibility-suggestion"',
        ):
            self.assertIn(marker, html)

        for marker in (
            "renderFeasibility(result)",
            "result?.feasibility || {}",
            "NEGATIVE_CASH",
            "RESERVE_BREACH",
            "safe_buy_budget_pln",
            "suggested_max_quantity",
        ):
            self.assertIn(marker, js)

    def test_old_opaque_kpi_strip_is_removed(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")

        self.assertNotIn('id="simulator-total"', html)
        self.assertNotIn('id="simulator-cash-after"', html)
        self.assertNotIn('id="simulator-top3"', html)
        self.assertNotIn('id="simulator-top5"', html)


if __name__ == "__main__":
    unittest.main()
