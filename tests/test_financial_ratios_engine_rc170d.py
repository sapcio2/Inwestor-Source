import unittest
from app.backend.financial_ratios import calculate_ratios

class FinancialRatiosEngineRC170dTests(unittest.TestCase):
    def test_calculates_core_ratios(self):
        r=calculate_ratios({"revenue":1000,"ebitda":200,"ebit":150,"net_income":100,"free_cash_flow":80,"total_assets":1000,"total_liabilities":400,"equity":600,"current_assets":300,"current_liabilities":150,"total_debt":240,"cash_and_cash_equivalents":40,"pretax_income":125,"tax_expense":25})
        self.assertAlmostEqual(r["roe_pct"],16.6666667,places=5); self.assertAlmostEqual(r["roa_pct"],10); self.assertAlmostEqual(r["roic_pct"],15)
        self.assertAlmostEqual(r["ebitda_margin_pct"],20); self.assertAlmostEqual(r["ebit_margin_pct"],15); self.assertAlmostEqual(r["net_margin_pct"],10); self.assertAlmostEqual(r["fcf_margin_pct"],8)
        self.assertAlmostEqual(r["debt_to_equity"],.4); self.assertAlmostEqual(r["current_ratio"],2); self.assertAlmostEqual(r["asset_turnover"],1)
    def test_missing_data_is_not_guessed(self):
        r=calculate_ratios({"revenue":100}); self.assertIsNone(r["roe_pct"]); self.assertIsNone(r["roic_pct"]); self.assertIsNone(r["current_ratio"])
    def test_zero_denominators_are_safe(self):
        r=calculate_ratios({"revenue":0,"equity":0,"current_liabilities":0,"net_income":10,"current_assets":20}); self.assertIsNone(r["net_margin_pct"]); self.assertIsNone(r["roe_pct"]); self.assertIsNone(r["current_ratio"])
if __name__ == "__main__": unittest.main()
