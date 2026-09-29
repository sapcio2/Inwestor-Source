import sqlite3
import unittest
from datetime import date

from app.services.gpw_report_metrics import refresh_gpw_official_report_metrics


class AleOverrideSafetyFix2Tests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        self.c.executescript("""
        CREATE TABLE report_publications(
            id INTEGER PRIMARY KEY,
            ticker TEXT,
            company_name TEXT,
            event_date TEXT,
            published_at TEXT,
            title TEXT,
            url TEXT,
            source TEXT,
            detected_at TEXT
        );

        CREATE TABLE report_metric_overrides(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT,
            event_date TEXT,
            period_end TEXT,
            metric TEXT,
            value REAL,
            currency TEXT,
            source TEXT,
            source_url TEXT,
            source_published_at TEXT,
            notes TEXT,
            verified_at TEXT,
            UNIQUE(ticker,event_date,period_end,metric)
        );

        CREATE TABLE financial_statements(
            id INTEGER PRIMARY KEY,
            market TEXT,
            ticker TEXT,
            period_end TEXT,
            period_type TEXT,
            fiscal_year INTEGER,
            fiscal_quarter INTEGER,
            currency TEXT,
            revenue REAL,
            ebitda REAL,
            ebit REAL,
            net_income REAL,
            eps REAL,
            operating_cash_flow REAL,
            free_cash_flow REAL,
            source TEXT,
            reported_at TEXT
        );

        INSERT INTO report_publications VALUES(
            1,'ALE','Allegro.eu S.A.','2026-09-17','2026-09-17T00:03:00',
            'ALLEGRO: Wyniki finansowe QSr /2026',
            'https://example.invalid/espi','BANKIER_ESPI','2026-09-18T17:00:23'
        );

        INSERT INTO financial_statements VALUES(
            1,'GPW','ALE','2026-06-30','QUARTERLY',2026,2,'PLN',
            3278100000,1007200000,731400000,529300000,0.52,
            1159200000,867100000,'YAHOO_FINANCE','2026-06-30'
        );
        """)

    def tearDown(self):
        self.c.close()

    def test_rejects_absurd_pap_values_and_keeps_plausible_ebitda(self):
        profile = """
        <html><body>
        <a href="/wiadomosc/Allegro-q3.html">Allegro wyniki</a>
        </body></html>
        """

        article = """
        <html><body>
        <h1>Dotychczasowe wyniki Allegro w trzecim kwartale powyżej oczekiwan</h1>
        <div>2026-09-17 14:10 publikacja</div>
        <p>
        W II kwartale 2026 przychody wyniosly 45,7 mln zl,
        EBITDA 1,03 mld zl, a zysk netto 3,2 mln zl.
        </p>
        </body></html>
        """

        table = """
        <html><body>
        <table>
        <tr><th>Nazwa (dane w tys. zl)</th><th>Cze 2026</th></tr>
        <tr><td>EBITDA</td><td>1 007 200</td></tr>
        </table>
        </body></html>
        """

        def fetch(url):
            if "profile/quote.html" in url:
                return profile
            if "Allegro-q3" in url:
                return article
            if "rachunek-zyskow-i-strat" in url:
                return table
            raise AssertionError("unexpected URL: " + url)

        result = refresh_gpw_official_report_metrics(
            self.c,
            fetch=fetch,
            today=date(2026, 9, 21),
            lookback_days=7,
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["processed"], 1)

        rows = self.c.execute(
            "SELECT metric,value,source FROM report_metric_overrides ORDER BY metric"
        ).fetchall()
        values = {row["metric"]: row["value"] for row in rows}

        # Dangerous PAP values must never become overrides.
        self.assertNotIn("revenue", values)
        self.assertNotIn("net_income", values)

        # Plausible EBITDA remains allowed.
        self.assertEqual(values["ebitda"], 1_030_000_000)

        item = result["items"][0]
        skipped = {
            (entry.get("metric"), entry.get("reason")): entry
            for entry in item["skipped"]
        }

        self.assertIn(("revenue", "article_canonical_conflict"), skipped)
        self.assertIn(("net_income", "article_canonical_conflict"), skipped)

        self.assertEqual(
            skipped[("revenue", "article_canonical_conflict")]["reference_value"],
            3_278_100_000,
        )
        self.assertEqual(
            skipped[("net_income", "article_canonical_conflict")]["reference_value"],
            529_300_000,
        )
        self.assertEqual(
            skipped[("revenue", "article_canonical_conflict")]["reference_source"],
            "CANONICAL_FINANCIAL_STATEMENT",
        )


if __name__ == "__main__":
    unittest.main()
