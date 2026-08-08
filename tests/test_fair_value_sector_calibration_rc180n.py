import sqlite3, unittest
from app.backend import fair_value, comparable_valuation
class RC180nTests(unittest.TestCase):
 def test_utilities_calibration(self):
  row={'sector':'Utilities','industry':'Utilities - Regulated Electric','pe':6.31,'pb':0.60,'ev_ebitda':2.79,'roe':8.5,'earnings_growth':-11.6,'free_cash_flow':-1,'market_cap':100}
  m,_=fair_value._models(row,20.42); d={x['model']:x for x in m}; self.assertLess(d['EARNINGS_MULTIPLE']['fair_value'],30); self.assertLess(d['EV_EBITDA']['fair_value'],40)
 def test_quality_fields(self):
  q=fair_value._proposal_quality_fields({'models':[{'fair_value':20},{'fair_value':30},{'fair_value':40},{'fair_value':50}],'confidence_score':69,'proposed_fair_value':35}); self.assertEqual(q['confidence_label'],'MEDIUM'); self.assertGreater(q['fair_value_high'],q['fair_value_low'])
 def test_sector_from_fundamentals(self):
  c=sqlite3.connect(':memory:'); c.execute('CREATE TABLE fundamentals(ticker TEXT,market TEXT,sector TEXT,updated_at TEXT)'); c.execute("INSERT INTO fundamentals VALUES('ENA','GPW','Utilities','2026')"); self.assertEqual(comparable_valuation._sector(c,'GPW','ENA'),'Utilities')
if __name__=='__main__': unittest.main()
