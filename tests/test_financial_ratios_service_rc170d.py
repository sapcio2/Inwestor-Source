import sqlite3, unittest
from app.backend.financial_ratios import latest_ratios, ratios_history, universe_ratios
from app.backend.financial_statements import save_financial_statement
from app.database.migrations import migrate
class FinancialRatiosServiceRC170dTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:"); self.c.row_factory=sqlite3.Row; migrate(self.c)
        self.c.execute("INSERT INTO market_intelligence_universe(market,ticker,name,currency,provider_ticker,enabled,favorite,created_at,updated_at) VALUES('GPW','AAA','AAA','PLN','AAA.WA',1,0,'x','x')")
        save_financial_statement(self.c,market='GPW',ticker='AAA',period_end='2025-12-31',period_type='ANNUAL',currency='PLN',revenue=1000,ebitda=200,ebit=150,net_income=100,free_cash_flow=80,total_assets=1000,total_liabilities=400,equity=600,current_assets=300,current_liabilities=150,total_debt=240,cash_and_cash_equivalents=40,pretax_income=125,tax_expense=25)
    def tearDown(self): self.c.close()
    def test_history_and_latest(self):
        self.assertEqual(ratios_history(self.c,market='GPW',ticker='AAA')["total"],1); self.assertAlmostEqual(latest_ratios(self.c,market='GPW',ticker='AAA')["item"]["roic_pct"],15)
    def test_universe_returns_latest(self): self.assertEqual(universe_ratios(self.c)["items"][0]["ticker"],'AAA')
if __name__ == '__main__': unittest.main()
