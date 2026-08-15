from __future__ import annotations
import sqlite3, unittest
from unittest.mock import patch
from app.api.internal import InwestorAPI
from app.database.db import init_schema

class WatchlistLegacySchemaCompatibilityRC1140gFix3Tests(unittest.TestCase):
    def _legacy_conn(self):
        conn = sqlite3.connect(':memory:', check_same_thread=False)
        conn.row_factory = sqlite3.Row
        init_schema(conn)
        conn.execute("INSERT INTO watchlist(ticker,name,market,currency,buy1,buy2,buy3,stop_loss,take_profit,enabled) VALUES('AAA','Alpha','GPW','PLN',9,8,7,6,12,1)")
        conn.commit()
        conn.execute('DROP TABLE IF EXISTS user_watchlist_settings')
        conn.commit()
        return conn

    def test_user_scoped_levels_fall_back_when_table_missing(self):
        conn = self._legacy_conn()
        try:
            api = InwestorAPI(conn)
            result = api.watchlist_update_levels(market='GPW', ticker='AAA', user_id=1, values={'buy1':12,'buy2':11,'buy3':10,'stop_loss':9,'take_profit':16,'notes':'legacy'})
            self.assertIsNotNone(result)
            row = conn.execute("SELECT buy1,buy2,buy3,stop_loss,take_profit,notes FROM watchlist WHERE ticker='AAA'").fetchone()
            self.assertEqual(tuple(row), (12.0,11.0,10.0,9.0,16.0,'legacy'))
        finally:
            conn.close()

    def test_user_scoped_read_falls_back_when_table_missing(self):
        conn = self._legacy_conn()
        try:
            api = InwestorAPI(conn)
            class I:
                id=1; ticker='AAA'; name='Alpha'; market='GPW'; currency='PLN'; group_name=''; sector=''; index_name=''; current_price=10.0; quote_time=''; buy1=9.0; buy2=8.0; buy3=7.0; fair_value=None; fair_value_source=''; margin_of_safety_pct=None; upside_pct=None; valuation_confidence=None; valuation_rating=''; valuation_created_at=''; dividend_yield=None; next_dividend_ex_date=''; next_dividend_payment_date=''; stop_loss=6.0; take_profit=12.0; target_weight=None; notes=''; enabled=True; signal='CZEKAJ'
            from dataclasses import asdict, dataclass
            @dataclass
            class D:
                id:int=1; ticker:str='AAA'; name:str='Alpha'; market:str='GPW'; currency:str='PLN'; group_name:str=''; sector:str=''; index_name:str=''; current_price:float=10.0; quote_time:str=''; buy1:float|None=9.0; buy2:float|None=8.0; buy3:float|None=7.0; fair_value:float|None=None; fair_value_source:str=''; margin_of_safety_pct:float|None=None; upside_pct:float|None=None; valuation_confidence:int|None=None; valuation_rating:str=''; valuation_created_at:str=''; dividend_yield:float|None=None; next_dividend_ex_date:str=''; next_dividend_payment_date:str=''; stop_loss:float|None=6.0; take_profit:float|None=12.0; target_weight:float|None=None; notes:str=''; enabled:bool=True; signal:str='CZEKAJ'
            with patch('app.api.internal.watchlist_service.get_items', return_value=[D()]):
                items = api.watchlist_items(user_id=1)
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]['ticker'], 'AAA')
        finally:
            conn.close()

if __name__ == '__main__': unittest.main()
