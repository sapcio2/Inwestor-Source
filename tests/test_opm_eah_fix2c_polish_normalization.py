from __future__ import annotations

import unittest
from app.services.gpw_report_metrics import _h1_row_metric

class OpmEahFix2CPolishNormalizationTests(unittest.TestCase):
    def test_real_opm_operating_profit_label(self):
        self.assertEqual(_h1_row_metric("III. II. Zysk (strata) z działalności operacyjnej"), "ebit")

    def test_real_eah_consolidated_operating_profit_label(self):
        self.assertEqual(_h1_row_metric("II. Zysk (strata) z działalności operacyjnej"), "ebit")

    def test_real_eah_standalone_operating_profit_label(self):
        self.assertEqual(_h1_row_metric("XXIII. Zysk (strata) z działalności operacyjnej"), "ebit")

    def test_operating_cash_flow_with_polish_l(self):
        self.assertEqual(_h1_row_metric("Przepływy pieniężne netto z działalności operacyjnej"), "operating_cash_flow")

    def test_revenue_and_net_income_unchanged(self):
        self.assertEqual(_h1_row_metric("Przychody ze sprzedaży"), "revenue")
        self.assertEqual(_h1_row_metric("Zysk (strata) netto"), "net_income")

if __name__ == "__main__":
    unittest.main()
