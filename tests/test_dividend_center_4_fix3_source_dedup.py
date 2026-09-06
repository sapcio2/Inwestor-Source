import sqlite3, unittest
from app.services.dividend_history import build_dividend_market_history

class DividendCenter4Fix3DedupTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:'); self.c.row_factory=sqlite3.Row
        self.c.execute('''CREATE TABLE dividend_history_external(ticker TEXT,company_name TEXT,ex_date TEXT,payment_date TEXT,amount_per_share REAL,currency TEXT,source TEXT,updated_at TEXT)''')
    def add(self,t,d,a,src,p=''):
        self.c.execute('INSERT INTO dividend_history_external VALUES(?,?,?,?,?,?,?,?)',(t,t,d,p,a,'PLN',src,''))
    def test_same_event_prefers_bankier(self):
        self.add('PZU','2025-09-24',4.47,'YFINANCE'); self.add('PZU','2025-09-23',4.47,'BANKIER','2025-10-16')
        r=build_dividend_market_history(self.c)
        self.assertEqual([(x['ex_date'],x['source']) for x in r['items']],[('2025-09-23','BANKIER')]); self.assertEqual(r['companies'][0]['history_count'],1)
    def test_weekend_gap_is_same_event(self):
        self.add('PZU','2024-09-16',4.34,'YFINANCE'); self.add('PZU','2024-09-13',4.34,'BANKIER')
        self.assertEqual(build_dividend_market_history(self.c)['count'],1)
    def test_real_installments_are_not_merged(self):
        self.add('ABC','2025-05-01',1.0,'BANKIER'); self.add('ABC','2025-06-01',1.0,'YFINANCE')
        self.assertEqual(build_dividend_market_history(self.c)['count'],2)
    def test_different_amount_is_not_merged(self):
        self.add('ABC','2025-05-01',1.0,'BANKIER'); self.add('ABC','2025-05-02',0.5,'YFINANCE')
        self.assertEqual(build_dividend_market_history(self.c)['count'],2)
    def test_yfinance_only_remains_visible(self):
        self.add('MSFT','2025-05-01',0.8,'YFINANCE')
        self.assertEqual(build_dividend_market_history(self.c)['items'][0]['source'],'YFINANCE')
