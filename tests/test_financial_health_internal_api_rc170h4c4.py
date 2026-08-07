import sqlite3
import unittest
from unittest.mock import patch
from app.api.internal import InwestorAPI

class FinancialHealthInternalAPIRC170h4c4Tests(unittest.TestCase):
    def test_internal_api_delegates(self):
        c=sqlite3.connect(":memory:"); c.row_factory=sqlite3.Row
        api=InwestorAPI(connection=c)
        expected={"market":"GPW","ticker":"AAA","score":88.0,"rating":"EXCELLENT","confidence_pct":100.0,"complete":True,"highest_severity":"INFO","risk_flag_count":0,"risk_flags":[],"drivers":[],"positive_drivers":[],"negative_drivers":[],"strongest_driver":None,"weakest_driver":None,"summary":"OK"}
        try:
            with patch("app.api.internal.financial_health_snapshot",return_value=expected) as mocked:
                result=api.market_intelligence_financial_health(market="gpw",ticker="aaa")
            self.assertEqual(result,expected)
            mocked.assert_called_once_with(c,market="gpw",ticker="aaa")
        finally:
            api.close()

if __name__=="__main__": unittest.main()
