from pathlib import Path
import sqlite3
import unittest

from app.services.report_center import build_report_center

ROOT = Path(__file__).resolve().parents[1]

class ReportCenterRC10bFix2ATests(unittest.TestCase):
    def setUp(self):
        self.service = (ROOT / "app/services/report_center.py").read_text(encoding="utf-8")
        self.route = (ROOT / "app/backend/routes/portfolio.py").read_text(encoding="utf-8")

    def conn(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        c.executescript("""
        CREATE TABLE trades(id INTEGER PRIMARY KEY,ticker TEXT,side TEXT,quantity REAL);
        CREATE TABLE trade_owners(trade_id INTEGER,user_id INTEGER);
        CREATE TABLE calendar_events(
          id INTEGER PRIMARY KEY,ticker TEXT,company_name TEXT,event_type TEXT,
          event_date TEXT,status TEXT DEFAULT 'PLANOWANE',source TEXT DEFAULT '',notes TEXT DEFAULT ''
        );
        CREATE TABLE calendar_event_owners(calendar_event_id INTEGER,user_id INTEGER);
        """)
        return c

    def add_event(self, c, ticker="AAA"):
        c.execute(
            "INSERT INTO calendar_events(id,ticker,company_name,event_type,event_date) VALUES(1,?,?,?,?)",
            (ticker, ticker + " SA", "RAPORT — WYNIKI", "2099-01-01"),
        )
        c.execute(
            "INSERT INTO calendar_event_owners(calendar_event_id,user_id) VALUES(1,1)"
        )

    def test_watchlist_owners_removed(self):
        self.assertNotIn('owner_table="watchlist_owners"', self.service)

    def test_route_passes_user_scoped_watchlist(self):
        self.assertIn("api.watchlist_items(", self.route)
        self.assertIn("user_id=user_id", self.route)
        self.assertIn("enabled_only=True", self.route)
        self.assertIn("watchlist_tickers=watchlist_tickers", self.route)

    def test_closed_position_is_not_portfolio(self):
        c = self.conn()
        c.executemany("INSERT INTO trades VALUES(?,?,?,?)",
                      [(1,"AAA","BUY",100),(2,"AAA","SELL",100)])
        c.executemany("INSERT INTO trade_owners VALUES(?,?)", [(1,1),(2,1)])
        self.add_event(c)
        item = build_report_center(c,user_id=1,watchlist_tickers=set())["items"][0]
        self.assertFalse(item["in_portfolio"])
        self.assertFalse(item["mine"])

    def test_open_position_is_portfolio(self):
        c = self.conn()
        c.executemany("INSERT INTO trades VALUES(?,?,?,?)",
                      [(1,"AAA","BUY",100),(2,"AAA","SELL",40)])
        c.executemany("INSERT INTO trade_owners VALUES(?,?)", [(1,1),(2,1)])
        self.add_event(c)
        item = build_report_center(c,user_id=1,watchlist_tickers=set())["items"][0]
        self.assertTrue(item["in_portfolio"])
        self.assertTrue(item["mine"])

    def test_watchlist_input_sets_context(self):
        c = self.conn()
        self.add_event(c,"NVDA")
        item = build_report_center(c,user_id=1,watchlist_tickers={"nvda"})["items"][0]
        self.assertTrue(item["in_watchlist"])
        self.assertTrue(item["mine"])

    def test_other_users_trade_does_not_mark_portfolio(self):
        c = self.conn()
        c.execute("INSERT INTO trades VALUES(1,'AAA','BUY',100)")
        c.execute("INSERT INTO trade_owners VALUES(1,2)")
        self.add_event(c)
        item = build_report_center(c,user_id=1,watchlist_tickers=set())["items"][0]
        self.assertFalse(item["in_portfolio"])

if __name__ == "__main__":
    unittest.main()
