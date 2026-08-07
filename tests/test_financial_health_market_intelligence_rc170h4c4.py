import sqlite3
import unittest
from unittest.mock import patch
from app.backend.market_intelligence import financial_health_snapshot

class FinancialHealthMarketIntelligenceRC170h4c4Tests(unittest.TestCase):
    def test_snapshot_shapes_result(self):
        c=sqlite3.connect(":memory:")
        source={"market":"GPW","ticker":"AAA","score":76.5,"rating":"GOOD","confidence_pct":90.0,"complete":False,"highest_severity":"WARNING","risk_flag_count":1,"risk_flags":[],"drivers":[],"positive_drivers":[],"negative_drivers":[],"strongest_driver":None,"weakest_driver":None,"summary":"OK"}
        try:
            with patch("app.backend.market_intelligence.financial_health_explainability",return_value=source) as mocked:
                result=financial_health_snapshot(c,market="gpw",ticker="aaa")
            mocked.assert_called_once_with(c,market="GPW",ticker="AAA")
            self.assertEqual(result["score"],76.5)
            self.assertEqual(result["rating"],"GOOD")
        finally: c.close()

    def test_identity_validation(self):
        c=sqlite3.connect(":memory:")
        try:
            with self.assertRaises(ValueError):
                financial_health_snapshot(c,market="",ticker="AAA")
        finally: c.close()

if __name__=="__main__": unittest.main()
