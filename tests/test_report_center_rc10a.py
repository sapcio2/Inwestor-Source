from pathlib import Path
import sqlite3
import unittest

from app.services.report_center import build_report_center

ROOT = Path(__file__).resolve().parents[1]


class ReportCenterRC10aTests(unittest.TestCase):
    def setUp(self):
        self.index = (ROOT / "app/frontend/index.html").read_text(encoding="utf-8")
        self.performance = (ROOT / "app/frontend/portfolio_performance.js").read_text(encoding="utf-8")
        self.styles = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")
        self.report = (ROOT / "app/frontend/report_center.js").read_text(encoding="utf-8")
        self.service = (ROOT / "app/services/report_center.py").read_text(encoding="utf-8")

    def test_reports_subview_exists(self):
        self.assertIn('data-portfolio-subview="reports"', self.index)
        self.assertIn('id="portfolio-report-center-panel"', self.index)

    def test_report_center_is_readonly(self):
        self.assertIn('/api/v1/portfolio/reports/calendar', self.report)
        self.assertNotIn('method: "POST"', self.report)
        self.assertNotIn('method: "PUT"', self.report)
        self.assertNotIn('method: "DELETE"', self.report)

    def test_report_center_filters_report_events(self):
        self.assertIn('includes("RAPORT")', self.report)
        self.assertIn('data-report-center-filter="upcoming"', self.index)
        self.assertIn('data-report-center-filter="past"', self.index)
        self.assertIn('data-report-center-filter="all"', self.index)

    def test_verified_sources_are_named(self):
        self.assertIn("STREFA_INWESTOROW", self.report)
        self.assertIn("YFINANCE", self.report)
        self.assertIn("Strefa Inwestorów", self.report)
        self.assertIn("Yahoo Finance", self.report)

    def test_lazy_loading_contract(self):
        self.assertIn("portfolio-report-center-panel", self.performance)
        self.assertIn('target === "reports"', self.performance)
        self.assertRegex(
            self.performance,
            r'import\("\./report_center\.js(?:\?v=[^"]+)?"\)',
        )

    def test_styles_present(self):
        self.assertIn(".portfolio-report-center-panel", self.styles)
        self.assertIn(".report-center-metrics-grid", self.styles)
        self.assertIn(".report-center-badge", self.styles)

    def test_private_calendar_owner_scope(self):
        self.assertIn("JOIN calendar_event_owners", self.service)
        self.assertIn("o.user_id=?", self.service)
        self.assertIn("trade_owners", self.service)
        self.assertIn("watchlist_tickers", self.service)
        self.assertNotIn('owner_table="watchlist_owners"', self.service)

    def test_frontend_uses_private_context(self):
        self.assertNotIn("/api/v1/dashboard/events", self.report)
        self.assertIn("in_portfolio: Boolean(item.in_portfolio)", self.report)
        self.assertIn("in_watchlist: Boolean(item.in_watchlist)", self.report)
        self.assertIn("Portfel + Watchlista", self.report)

    def test_user_isolation_practical(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        c.executescript(
            '''
            CREATE TABLE calendar_events (
                id INTEGER PRIMARY KEY,
                ticker TEXT,
                company_name TEXT,
                event_type TEXT,
                event_date TEXT,
                status TEXT,
                source TEXT,
                notes TEXT
            );
            CREATE TABLE calendar_event_owners (
                calendar_event_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL
            );
            CREATE TABLE trades(
                id INTEGER PRIMARY KEY,
                ticker TEXT NOT NULL,
                side TEXT NOT NULL DEFAULT 'BUY',
                quantity REAL NOT NULL DEFAULT 1
            );
            CREATE TABLE trade_owners (
                trade_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL
            );
            CREATE TABLE watchlist (
                id INTEGER PRIMARY KEY,
                ticker TEXT,
                enabled INTEGER
            );
            CREATE TABLE watchlist_owners (
                watchlist_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL
            );
            '''
        )
        c.execute(
            "INSERT INTO calendar_events VALUES(1,'PZU','PZU','RAPORT — WYNIKI','2099-01-01','PLANOWANE','YFINANCE','')"
        )
        c.execute(
            "INSERT INTO calendar_events VALUES(2,'NVDA','Nvidia','RAPORT — WYNIKI','2099-01-02','PLANOWANE','YFINANCE','')"
        )
        c.execute("INSERT INTO calendar_event_owners VALUES(1,1)")
        c.execute("INSERT INTO calendar_event_owners VALUES(2,2)")
        c.execute("INSERT INTO trades(id,ticker) VALUES(1,'PZU')")
        c.execute("INSERT INTO trade_owners VALUES(1,1)")
        c.commit()

        one = build_report_center(c, user_id=1)
        two = build_report_center(c, user_id=2)

        self.assertEqual([x["ticker"] for x in one["items"]], ["PZU"])
        self.assertEqual([x["ticker"] for x in two["items"]], ["NVDA"])
        self.assertTrue(one["items"][0]["in_portfolio"])
        self.assertFalse(two["items"][0]["in_portfolio"])


if __name__ == "__main__":
    unittest.main()
