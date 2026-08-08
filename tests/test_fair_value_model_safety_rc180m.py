from __future__ import annotations

import sqlite3
import unittest

from app.backend.fair_value import _apply_model_safety, _models


class FairValueModelSafetyRC180mTests(unittest.TestCase):
    def setUp(self):
        self.conn=sqlite3.connect(':memory:')
        self.conn.row_factory=sqlite3.Row
        self.addCleanup(self.conn.close)

    def test_izs_extreme_fcf_yield_is_excluded(self):
        row={
            'pe':3.8076925,'pb':0.34141853,'ev_ebitda':-0.413,
            'roe':9.232,'earnings_growth':3.935,
            'market_cap':97249680.0,'free_cash_flow':356725888.0,
            'debt_to_equity':34.276,
        }
        models,warnings=_models(row,3.0)
        safe,warnings=_apply_model_safety(
            self.conn,market='GPW',ticker='IZS',row=row,price=3.0,
            models=models,warnings=warnings,
        )
        names={item['model'] for item in safe}
        self.assertNotIn('FCF_YIELD',names)
        self.assertTrue(any('FCF yield' in item and '[SAFETY]' in item for item in warnings))
        self.assertLess(max(item['fair_value'] for item in safe),20.0)

    def test_ent_dcf_and_fcf_outliers_do_not_dominate(self):
        row={
            'market_cap':978941248.0,'free_cash_flow':372327872.0,
            'debt_to_equity':682.793,
        }
        models=[
            {'model':'EARNINGS_MULTIPLE','label':'P/E','fair_value':24.39,'weight':35,'details':''},
            {'model':'BOOK_VALUE','label':'P/BV','fair_value':31.73,'weight':20,'details':''},
            {'model':'EV_EBITDA','label':'EV','fair_value':77.24,'weight':25,'details':''},
            {'model':'FCF_YIELD','label':'FCF','fair_value':373.42,'weight':20,'details':''},
            {'model':'DCF','label':'DCF','fair_value':542.59,'weight':35,'details':''},
            {'model':'COMPARABLES','label':'Comp','fair_value':176.50,'weight':30,'details':''},
        ]
        safe,warnings=_apply_model_safety(
            self.conn,market='GPW',ticker='ENT',row=row,price=54.0,
            models=models,warnings=['Brak sektora dla GPW:ENT; użyto median rynku GPW.'],
        )
        names={item['model'] for item in safe}
        self.assertNotIn('FCF_YIELD',names)
        self.assertNotIn('DCF',names)
        comparable=next(item for item in safe if item['model']=='COMPARABLES')
        self.assertLessEqual(comparable['weight'],4)
        self.assertGreaterEqual(sum('[SAFETY]' in item for item in warnings),3)

    def test_kgh_cluster_is_preserved(self):
        row={'market_cap':70590005248.0,'free_cash_flow':-1950875008.0,'debt_to_equity':16.957}
        models=[
            {'model':'EARNINGS_MULTIPLE','label':'P/E','fair_value':486.78,'weight':35,'details':''},
            {'model':'BOOK_VALUE','label':'P/BV','fair_value':438.53,'weight':20,'details':''},
            {'model':'EV_EBITDA','label':'EV','fair_value':411.50,'weight':25,'details':''},
            {'model':'COMPARABLES','label':'Comp','fair_value':624.66,'weight':30,'details':''},
        ]
        safe,_=_apply_model_safety(
            self.conn,market='GPW',ticker='KGH',row=row,price=350.85,
            models=models,warnings=["Za mało porównywalnych spółek w sektorze 'Basic Materials'; użyto median rynku GPW."],
        )
        self.assertEqual({item['model'] for item in safe},{'EARNINGS_MULTIPLE','BOOK_VALUE','EV_EBITDA','COMPARABLES'})
        self.assertEqual(next(item for item in safe if item['model']=='COMPARABLES')['weight'],15)

    def test_no_hard_price_cap_is_introduced(self):
        source=__import__('pathlib').Path('app/backend/fair_value.py').read_text(encoding='utf-8')
        self.assertNotIn('2 * price',source)
        self.assertNotIn('price * 2',source)
        self.assertNotIn('min(fv,',source)


if __name__=='__main__':
    unittest.main()
