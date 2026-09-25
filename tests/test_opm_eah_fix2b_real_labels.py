from __future__ import annotations
import unittest
from app.services.gpw_report_metrics import _h1_row_metric, extract_bankier_half_year_metrics

class OpmEahFix2BTests(unittest.TestCase):
    def test_exact_real_opm_ebit_label(self):
        self.assertEqual(
            _h1_row_metric("III. II. Zysk (strata) z działalności operacyjnej"),
            "ebit",
        )

    def test_exact_real_eah_ebit_labels(self):
        self.assertEqual(
            _h1_row_metric("II. Zysk (strata) z działalności operacyjnej"),
            "ebit",
        )
        self.assertEqual(
            _h1_row_metric("XXIII. Zysk (strata) z działalności operacyjnej"),
            "ebit",
        )

    def test_eah_consolidated_with_real_year_header(self):
        html = """
        <table>
          <tr><td></td><td>WYBRANE DANE FINANSOWE</td><td>w tys.</td><td>PLN</td><td>w tys.</td><td>EUR</td></tr>
          <tr><td></td><td></td><td>2026</td><td>2025</td><td>2026</td><td>2025</td></tr>
          <tr><td></td><td>Dane dotyczące skonsolidowanego sprawozdania finansowego</td><td></td><td></td><td></td><td></td></tr>
          <tr><td></td><td>Przychody ze sprzedaży</td><td>157 777,00</td><td>142 485,00</td><td>37 100,00</td><td>33 000,00</td></tr>
          <tr><td></td><td>II. Zysk (strata) z działalności operacyjnej</td><td>6 163,00</td><td>5 703,00</td><td>1 449,00</td><td>1 320,00</td></tr>
          <tr><td></td><td>Zysk (strata) netto</td><td>2 455,00</td><td>3 178,00</td><td>577,00</td><td>736,00</td></tr>
          <tr><td></td><td>Dane dotyczące jednostkowego sprawozdania finansowego</td><td></td><td></td><td></td><td></td></tr>
          <tr><td></td><td>Przychody ze sprzedaży</td><td>155 533,00</td><td>139 698,00</td><td>1</td><td>1</td></tr>
          <tr><td></td><td>XXIII. Zysk (strata) z działalności operacyjnej</td><td>6 398,00</td><td>5 772,00</td><td>1</td><td>1</td></tr>
          <tr><td></td><td>Zysk (strata) netto</td><td>2 717,00</td><td>3 317,00</td><td>1</td><td>1</td></tr>
        </table>
        """
        got=extract_bankier_half_year_metrics(html,period_end="2026-06-30")
        self.assertEqual(got["2026-06-30"]["revenue"],157777000.0)
        self.assertEqual(got["2025-06-30"]["revenue"],142485000.0)
        self.assertEqual(got["2026-06-30"]["ebit"],6163000.0)
        self.assertEqual(got["2026-06-30"]["net_income"],2455000.0)
        self.assertNotEqual(got["2026-06-30"]["revenue"],155533000.0)

if __name__=="__main__":
    unittest.main()
