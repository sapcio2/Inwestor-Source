import sqlite3
import unittest
from app.backend.market_intelligence import list_fundamentals

class MarketIntelligenceEnrichmentRC160eTests(unittest.TestCase):
    def test_list_contains_quote_active_and_proposed_values(self):
        c=sqlite3.connect(':memory:'); c.row_factory=sqlite3.Row
        c.executescript('''
        CREATE TABLE fundamentals(ticker TEXT,name TEXT,market TEXT,currency TEXT,provider_ticker TEXT,updated_at TEXT,source TEXT,fundamental_score INTEGER,fundamental_rating TEXT,pe REAL,pb REAL,ev_ebitda REAL,roe REAL,net_margin REAL,revenue_growth REAL,earnings_growth REAL,debt_to_equity REAL,free_cash_flow REAL,total_revenue REAL,net_income REAL);
        CREATE TABLE quotes(ticker TEXT,price REAL,quote_time TEXT);
        CREATE TABLE watchlist(market TEXT,ticker TEXT,fair_value REAL);
        CREATE TABLE fair_value_proposals(id INTEGER PRIMARY KEY,market TEXT,ticker TEXT,proposed_fair_value REAL,confidence_score INTEGER,status TEXT,created_at TEXT);
        INSERT INTO fundamentals VALUES('AAA','Alpha','GPW','PLN','AAA.WA','2026-08-06','test',80,'GOOD',10,1,6,12,8,5,4,20,100,1000,100);
        INSERT INTO quotes VALUES('AAA',100,'2026-08-06');
        INSERT INTO watchlist VALUES('GPW','AAA',110);
        INSERT INTO fair_value_proposals VALUES(1,'GPW','AAA',120,80,'PENDING','2026-08-06');
        ''')
        item=list_fundamentals(c)['items'][0]
        self.assertEqual(item['current_price'],100)
        self.assertEqual(item['active_fair_value'],110)
        self.assertEqual(item['proposed_fair_value'],120)
        self.assertEqual(item['potential_pct'],20)
        c.close()

if __name__=='__main__': unittest.main()
