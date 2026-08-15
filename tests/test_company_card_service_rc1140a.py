from __future__ import annotations
import sqlite3, unittest
from unittest.mock import patch
import pandas as pd
from app.backend.company_card import company_card_history
class CompanyCardServiceRC1140aTests(unittest.TestCase):
    def setUp(self):
        self.conn=sqlite3.connect(":memory:"); self.conn.row_factory=sqlite3.Row
        self.conn.execute("CREATE TABLE instruments(ticker TEXT, market TEXT, name TEXT, ticker_full TEXT, currency TEXT)")
        self.conn.execute("INSERT INTO instruments VALUES('AMZN','USA','Amazon','AMZN.US','USD')")
    def tearDown(self): self.conn.close()
    def frame(self):
        idx=pd.date_range('2025-01-01',periods=260,freq='D'); base=pd.Series(range(260),index=idx,dtype=float)+100.0
        return pd.DataFrame({'Open':base-1,'High':base+2,'Low':base-2,'Close':base,'Volume':1000},index=idx)
    @patch('app.backend.company_card.history')
    def test_payload(self,mocked):
        mocked.return_value=self.frame(); data=company_card_history(self.conn,market='USA',ticker='AMZN',period='6m')
        self.assertEqual(data['ticker'],'AMZN'); self.assertEqual(data['currency'],'USD'); self.assertIn('ema20',data['technical']); self.assertGreater(len(data['points']),200)
    def test_rejects_unknown_period(self):
        with self.assertRaises(ValueError): company_card_history(self.conn,market='USA',ticker='AMZN',period='7y')
