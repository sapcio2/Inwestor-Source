from __future__ import annotations

import sqlite3
import unittest
from datetime import date

from app.services.gpw_report_metrics import (
    extract_bankier_quarterly_table_metrics,
    extract_bankier_result_article_metrics,
    expected_period_end,
    refresh_gpw_official_report_metrics,
)
from app.services.report_metric_overrides import (
    get_report_metric_overrides,
    save_report_metric_override,
)

TABLE_HTML = '''
<html><body><table>
<tr><th>Nazwa (dane w tys. zł)</th><th>Mar 2026</th><th>Cze 2026</th></tr>
<tr><td>Przychody z podstawowej działalności operacyjnej</td><td>9 507 000</td><td>7 755 000</td></tr>
<tr><td>Zysk/strata z działalności operacyjnej</td><td>1 401 000</td><td>915 000</td></tr>
<tr><td>Zysk/strata netto udziałowców jednostki dominującej</td><td>979 000</td><td>586 000</td></tr>
<tr><td>EBITDA</td><td>2 071 000</td><td>1 606 000</td></tr>
</table></body></html>
'''

ARTICLE_HTML = '''
<html><body>
<h1>Tauron z 586 mln zł zysku netto w II kwartale. EBITDA wyniosła 1,606 mld zł</h1>
<div>2026-09-09 18:02 publikacja</div>
<p>Grupa Tauron miała w II kwartale 2026 roku 1,606 mld zł EBITDA i 586 mln zł zysku netto.</p>
<p>Zysk operacyjny w II kwartale wyniósł 915 mln zł.</p>
<p>W I półroczu EBITDA wyniosła 3,7 mld zł.</p>
</body></html>
'''

PROFILE_HTML = '''
<html><body>
<a href="/wiadomosc/Tauron-wyniki-II-kwartal-123.html">Tauron wyniki</a>
</body></html>
'''


class AutomaticOfficialMetricsTests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        self.c.execute(
            '''CREATE TABLE report_publications(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                company_name TEXT NOT NULL DEFAULT '',
                event_date TEXT NOT NULL,
                published_at TEXT NOT NULL,
                title TEXT NOT NULL DEFAULT '',
                url TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'BANKIER_ESPI',
                detected_at TEXT NOT NULL,
                UNIQUE(ticker,event_date,source)
            )'''
        )
        self.c.execute(
            '''INSERT INTO report_publications(
                ticker,company_name,event_date,published_at,title,url,source,detected_at
            ) VALUES(
                'TPE','Tauron','2026-09-09','2026-09-09T17:21:00',
                'TAURONPE: Wyniki finansowe PSr /2026',
                'https://example.invalid/formal','BANKIER_ESPI','2026-09-09T17:22:00'
            )'''
        )

    def tearDown(self):
        self.c.close()

    def test_expected_period_end(self):
        self.assertEqual(expected_period_end("2026-09-09"), "2026-06-30")
        self.assertEqual(expected_period_end("2026-03-20"), "2025-12-31")

    def test_table_parser_extracts_target_quarter(self):
        r = extract_bankier_quarterly_table_metrics(TABLE_HTML, period_end="2026-06-30")
        self.assertEqual(r["revenue"], 7_755_000_000)
        self.assertEqual(r["ebitda"], 1_606_000_000)
        self.assertEqual(r["ebit"], 915_000_000)
        self.assertEqual(r["net_income"], 586_000_000)

    def test_article_parser_uses_target_quarter_only(self):
        r, published = extract_bankier_result_article_metrics(
            ARTICLE_HTML, period_end="2026-06-30"
        )
        self.assertEqual(r["ebitda"], 1_606_000_000)
        self.assertEqual(r["ebit"], 915_000_000)
        self.assertEqual(r["net_income"], 586_000_000)
        self.assertEqual(published, "2026-09-09T18:02:00")

    def test_refresh_combines_article_and_table(self):
        def fetch(url):
            if url == "https://example.invalid/formal":
                return "<html><body><p>Formal report fixture without cumulative H1 table.</p></body></html>"
            if "profile/quote.html" in url:
                return PROFILE_HTML
            if "Tauron-wyniki-II-kwartal-123.html" in url:
                return ARTICLE_HTML
            if "rachunek-zyskow-i-strat" in url:
                return TABLE_HTML
            raise AssertionError(url)

        result = refresh_gpw_official_report_metrics(
            self.c, fetch=fetch, today=date(2026, 9, 12), lookback_days=7
        )
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["saved"], 4)

        o = get_report_metric_overrides(
            self.c,
            ticker="TPE",
            event_date="2026-09-09",
            period_end="2026-06-30",
        )
        self.assertEqual(o["values"]["revenue"], 7_755_000_000)
        self.assertEqual(o["values"]["ebitda"], 1_606_000_000)
        self.assertEqual(o["values"]["ebit"], 915_000_000)
        self.assertEqual(o["values"]["net_income"], 586_000_000)

        by_metric = {x["metric"]: x for x in o["items"]}
        self.assertEqual(by_metric["ebitda"]["source"], "BANKIER_PAP_RESULT_ARTICLE")
        self.assertEqual(by_metric["ebit"]["source"], "BANKIER_PAP_RESULT_ARTICLE")
        self.assertEqual(by_metric["net_income"]["source"], "BANKIER_PAP_RESULT_ARTICLE")
        self.assertEqual(by_metric["revenue"]["source"], "BANKIER_NOTORIA_QUARTERLY")

    def test_verified_value_not_overwritten_by_lower_priority(self):
        save_report_metric_override(
            self.c,
            ticker="TPE",
            event_date="2026-09-09",
            period_end="2026-06-30",
            metric="ebitda",
            value=1_606_000_000,
            currency="PLN",
            source="BANKIER_PAP_FINAL",
            source_url="https://example.invalid/verified",
        )

        def fetch(url):
            if "profile/quote.html" in url:
                return "<html></html>"
            if "rachunek-zyskow-i-strat" in url:
                return TABLE_HTML.replace("1 606 000", "1 700 000")
            raise AssertionError(url)

        refresh_gpw_official_report_metrics(
            self.c, fetch=fetch, today=date(2026, 9, 12), lookback_days=7
        )
        o = get_report_metric_overrides(
            self.c,
            ticker="TPE",
            event_date="2026-09-09",
            period_end="2026-06-30",
        )
        self.assertEqual(o["values"]["ebitda"], 1_606_000_000)
        src = next(x["source"] for x in o["items"] if x["metric"] == "ebitda")
        self.assertEqual(src, "BANKIER_PAP_FINAL")


if __name__ == "__main__":
    unittest.main()
