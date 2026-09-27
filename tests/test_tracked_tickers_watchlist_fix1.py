import sqlite3
import unittest
from app.services.events_center import tracked_tickers
class TrackedTickersWatchlistFix1Tests(unittest.TestCase):
    def db(self):
        c=sqlite3.connect(":memory:"); c.row_factory=sqlite3.Row
        c.executescript("""
        CREATE TABLE instruments(ticker TEXT PRIMARY KEY,ticker_full TEXT NOT NULL,name TEXT NOT NULL,market TEXT NOT NULL,currency TEXT NOT NULL);
        CREATE TABLE trades(ticker TEXT);
        CREATE TABLE watchlist(id INTEGER PRIMARY KEY,ticker TEXT NOT NULL,name TEXT NOT NULL DEFAULT '',market TEXT NOT NULL DEFAULT '',enabled INTEGER NOT NULL DEFAULT 1);
        """)
        return c
    def test_watchlist_only_gpw_is_tracked(self):
        c=self.db(); c.execute("INSERT INTO watchlist(ticker,name,market,enabled) VALUES('CRJ','Creepy Jar','GPW',1)")
        d={x["ticker"]:x for x in tracked_tickers(c)}
        self.assertEqual(d["CRJ"]["provider_ticker"],"CRJ.WA")
    def test_11b_watchlist_only_is_tracked(self):
        c=self.db(); c.execute("INSERT INTO watchlist(ticker,name,market,enabled) VALUES('11B','11 bit studios','GPW',1)")
        d={x["ticker"]:x for x in tracked_tickers(c)}
        self.assertEqual(d["11B"]["provider_ticker"],"11B.WA")
    def test_instrument_remains_canonical_and_unique(self):
        c=self.db(); c.execute("INSERT INTO instruments VALUES('ATG','ATG.PL','ATM canonical','GPW','PLN')")
        c.execute("INSERT INTO trades VALUES('ATG')"); c.execute("INSERT INTO watchlist(ticker,name,market,enabled) VALUES('ATG','ATM watchlist','GPW',1)")
        m=[x for x in tracked_tickers(c) if x["ticker"]=="ATG"]
        self.assertEqual(len(m),1); self.assertEqual(m[0]["name"],"ATM canonical")
    def test_disabled_watchlist_only_is_ignored(self):
        c=self.db(); c.execute("INSERT INTO watchlist(ticker,name,market,enabled) VALUES('CRJ','Creepy Jar','GPW',0)")
        self.assertNotIn("CRJ",{x["ticker"] for x in tracked_tickers(c)})
