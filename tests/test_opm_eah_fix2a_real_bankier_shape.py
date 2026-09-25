from __future__ import annotations

import unittest

from app.services.gpw_report_metrics import extract_bankier_half_year_metrics


class OpmEahFix2ARealShapeTests(unittest.TestCase):

    def test_opm_real_bankier_shape(self):
        html = """
        <table>
          <tr><td></td><td>WYBRANE DANE FINANSOWE</td><td>w tys.</td><td>PLN</td><td>w tys.</td><td>EUR</td></tr>
          <tr><td></td><td>półrocze /</td><td>2026</td><td>półrocze /</td><td>2025</td><td>półrocze /</td><td>2026</td><td>półrocze /</td><td>2025</td></tr>
          <tr><td></td><td>I. Przychody ze sprzedaży produktów, towarów i materiałów</td><td>46 261,00</td><td>39 099,00</td><td>10 882,00</td><td>9 263,00</td></tr>
          <tr><td></td><td>III. II. Zysk (strata) z działalności operacyjnej</td><td>816,00</td><td>-5 253,00</td><td>192,00</td><td>-1 245,00</td></tr>
          <tr><td></td><td>V. IV. Zysk (strata) netto</td><td>347,00</td><td>-4 574,00</td><td>82,00</td><td>-1 084,00</td></tr>
          <tr><td></td><td>X. X. Zysk (strata) na jedną akcję zwykłą w PLN / EUR *</td><td>0,04</td><td>-0,58</td><td>0,01</td><td>-0,14</td></tr>
        </table>
        """

        got = extract_bankier_half_year_metrics(
            html,
            period_end="2026-06-30",
        )

        self.assertEqual(got["2026-06-30"]["revenue"], 46261000.0)
        self.assertEqual(got["2025-06-30"]["revenue"], 39099000.0)
        self.assertEqual(got["2026-06-30"]["ebit"], 816000.0)
        self.assertEqual(got["2025-06-30"]["net_income"], -4574000.0)
        self.assertEqual(got["2026-06-30"]["eps"], 0.04)

    def test_eah_prefers_consolidated_section(self):
        html = """
        <table>
          <tr><td></td><td>WYBRANE DANE FINANSOWE</td><td>w tys.</td><td>PLN</td><td>w tys.</td><td>EUR</td></tr>
          <tr><td></td><td></td><td>2026</td><td>2025</td><td>2026</td><td>2025</td></tr>
          <tr><td>Dane dotyczące skonsolidowanego sprawozdania finansowego</td></tr>
          <tr><td></td><td>Przychody ze sprzedaży</td><td>157 777</td><td>142 485</td><td>37 100</td><td>33 000</td></tr>
          <tr><td></td><td>Zysk (strata) z działalności operacyjnej</td><td>6 163</td><td>5 703</td><td>1 450</td><td>1 320</td></tr>
          <tr><td></td><td>Zysk (strata) netto</td><td>2 455</td><td>3 178</td><td>577</td><td>736</td></tr>
          <tr><td>Dane dotyczące jednostkowego sprawozdania finansowego</td></tr>
          <tr><td></td><td>Przychody ze sprzedaży</td><td>155 533</td><td>139 698</td><td>1</td><td>1</td></tr>
          <tr><td></td><td>Zysk (strata) z działalności operacyjnej</td><td>6 398</td><td>5 772</td><td>1</td><td>1</td></tr>
          <tr><td></td><td>Zysk (strata) netto</td><td>2 717</td><td>3 317</td><td>1</td><td>1</td></tr>
        </table>
        """

        got = extract_bankier_half_year_metrics(
            html,
            period_end="2026-06-30",
        )

        self.assertEqual(got["2026-06-30"]["revenue"], 157777000.0)
        self.assertEqual(got["2025-06-30"]["revenue"], 142485000.0)
        self.assertEqual(got["2026-06-30"]["ebit"], 6163000.0)
        self.assertEqual(got["2026-06-30"]["net_income"], 2455000.0)
        self.assertNotEqual(got["2026-06-30"]["revenue"], 155533000.0)


if __name__ == "__main__":
    unittest.main()
