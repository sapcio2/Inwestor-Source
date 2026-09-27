import unittest
from app.services.gpw_report_metrics import extract_bankier_half_year_metrics

def _html(rows):
    body = "\n".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f"<html><body><table>{body}</table></body></html>"

class H1ScaleFix2Tests(unittest.TestCase):
    def test_normal_thousands_table_stays_scaled(self):
        html = _html([
            ["WYBRANE DANE FINANSOWE","w tys.","PLN","w tys.","EUR"],
            ["półrocze /","2026","półrocze /","2025","półrocze /","2026","półrocze /","2025"],
            ["I. Przychody ze sprzedaży","46 261,00","39 099,00","10 882,00","9 263,00"],
            ["II. Zysk (strata) z działalności operacyjnej","816,00","-5 253,00","192,00","-1 245,00"],
            ["III. Zysk (strata) netto","347,00","-4 574,00","82,00","-1 084,00"],
        ])
        r = extract_bankier_half_year_metrics(html, period_end="2026-06-30")
        self.assertEqual(r["2026-06-30"]["revenue"], 46_261_000.0)
        self.assertEqual(r["2025-06-30"]["revenue"], 39_099_000.0)

    def test_mislabeled_full_units_are_not_scaled(self):
        html = _html([
            ["WYBRANE DANE FINANSOWE","w tys.","PLN","w tys.","EUR"],
            ["półrocze /","2026","półrocze /","2025","półrocze /","2026","półrocze /","2025"],
            ["I. Przychody ze sprzedaży","45 065 461,00","57 241 575,00","10 598 152,00","13 561 783,00"],
            ["II. EBITDA","15 667 030,00","29 015 601,00","3 684 453,00","6 874 432,00"],
            ["III. Zysk/strata z działalności operacyjnej","-4 324 551,00","18 068 721,00","-1 017 015,00","4 280 876,00"],
            ["IV. Zysk (strata) netto","-995 093,00","8 482 905,00","-234 018,00","2 009 786,00"],
            ["V. Przepływy pieniężne netto z działalności operacyjnej","21 517 507,00","-22 833,00","5 060 323,00","-5 410,00"],
        ])
        r = extract_bankier_half_year_metrics(html, period_end="2026-06-30")
        self.assertEqual(r["2026-06-30"]["revenue"], 45_065_461.0)
        self.assertEqual(r["2026-06-30"]["ebitda"], 15_667_030.0)
        self.assertEqual(r["2026-06-30"]["ebit"], -4_324_551.0)
        self.assertEqual(r["2026-06-30"]["net_income"], -995_093.0)
        self.assertEqual(r["2026-06-30"]["operating_cash_flow"], 21_517_507.0)

    def test_missing_eur_columns_keeps_declared_scale(self):
        html = _html([
            ["WYBRANE DANE FINANSOWE","w tys.","PLN"],
            ["półrocze /","2026","półrocze /","2025"],
            ["I. Przychody ze sprzedaży","2 000 000,00","1 500 000,00"],
            ["II. Zysk (strata) z działalności operacyjnej","100 000,00","90 000,00"],
            ["III. Zysk (strata) netto","80 000,00","70 000,00"],
        ])
        r = extract_bankier_half_year_metrics(html, period_end="2026-06-30")
        self.assertEqual(r["2026-06-30"]["revenue"], 2_000_000_000.0)

    def test_implausible_fx_keeps_declared_scale(self):
        html = _html([
            ["WYBRANE DANE FINANSOWE","w tys.","PLN","w tys.","EUR"],
            ["półrocze /","2026","półrocze /","2025","półrocze /","2026","półrocze /","2025"],
            ["I. Przychody ze sprzedaży","2 000 000,00","1 500 000,00","50 000,00","40 000,00"],
            ["II. Zysk (strata) z działalności operacyjnej","100 000,00","90 000,00","2 500,00","2 250,00"],
            ["III. Zysk (strata) netto","80 000,00","70 000,00","2 000,00","1 750,00"],
        ])
        r = extract_bankier_half_year_metrics(html, period_end="2026-06-30")
        self.assertEqual(r["2026-06-30"]["revenue"], 2_000_000_000.0)

if __name__ == "__main__":
    unittest.main()
