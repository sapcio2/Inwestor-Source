import unittest

from app.services.gpw_report_metrics import (
    _amount_to_value,
    extract_bankier_result_article_metrics,
)


class RC15b3ParserRegressionTests(unittest.TestCase):
    def test_atal_sales_target_is_not_revenue(self):
        html = """
        <html><body>
        <div>2026-09-11 13:24 publikacja</div>
        <p>Atal podniósł cel sprzedaży na 2026 rok do 3,2-3,5 tys. mieszkań.</p>
        </body></html>
        """
        metrics, _ = extract_bankier_result_article_metrics(
            html,
            period_end="2026-06-30",
        )
        self.assertNotIn("revenue", metrics)

    def test_polish_dot_thousands_separator(self):
        self.assertEqual(_amount_to_value("5.639", "mln"), 5_639_000_000)
        self.assertEqual(_amount_to_value("1,2", "mld"), 1_200_000_000)

    def test_enea_multi_metric_sentence_with_jd(self):
        html = """
        <html><body>
        <div>2026-09-10 17:58 publikacja</div>
        <p>Grupa Enea miała w II kwartale 2026 roku 1,2 mld zł skonsolidowanego zysku EBITDA, a zysk netto j.d. wyniósł 568 mln zł.</p>
        <p>Enea podała, że przychody ze sprzedaży w II kwartale 2026 roku wyniosły 5.639 mln zł.</p>
        </body></html>
        """
        metrics, published = extract_bankier_result_article_metrics(
            html,
            period_end="2026-06-30",
        )
        self.assertEqual(published, "2026-09-10T17:58:00")
        self.assertEqual(metrics["ebitda"], 1_200_000_000)
        self.assertEqual(metrics["net_income"], 568_000_000)
        self.assertEqual(metrics["revenue"], 5_639_000_000)

    def test_tauron_target_quarter_not_half_year(self):
        html = """
        <html><body>
        <div>2026-09-09 18:02 publikacja</div>
        <p>Grupa Tauron miała w II kwartale 2026 roku 1,606 mld zł EBITDA i 586 mln zł zysku netto.</p>
        <p>Zysk operacyjny w II kwartale wyniósł 915 mln zł.</p>
        <p>W I półroczu EBITDA wyniosła 3,7 mld zł.</p>
        </body></html>
        """
        metrics, _ = extract_bankier_result_article_metrics(
            html,
            period_end="2026-06-30",
        )
        self.assertEqual(metrics["ebitda"], 1_606_000_000)
        self.assertEqual(metrics["net_income"], 586_000_000)
        self.assertEqual(metrics["ebit"], 915_000_000)


if __name__ == "__main__":
    unittest.main()
