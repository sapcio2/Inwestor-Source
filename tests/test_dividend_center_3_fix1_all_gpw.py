import sqlite3
import unittest
from app.services.dividend_forecast import build_dividend_forecast


class DividendCenter3AllGPWTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("""
            CREATE TABLE calendar_events (
                id INTEGER PRIMARY KEY, ticker TEXT, company_name TEXT,
                event_type TEXT, event_date TEXT, payment_date TEXT,
                amount_per_share REAL, currency TEXT, status TEXT,
                source TEXT, notes TEXT
            )
        """)
        rows = [
            (1,"EAH","Esotiq & Henderson","DYWIDENDA — PRAWO","2026-09-25","2026-12-17",3.0,"PLN","PLANOWANE","BANKIER",""),
            (2,"PZU","PZU","DYWIDENDA — PRAWO","2026-09-15","2026-10-08",4.8,"PLN","PLANOWANE","BANKIER",""),
        ]
        self.conn.executemany("INSERT INTO calendar_events VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)

    def tearDown(self):
        self.conn.close()

    def test_returns_all_gpw_and_enriches_owned_accounts(self):
        positions = [
            {"ticker":"EAH","market":"GPW","name":"Esotiq & Henderson","shares":500,"account_number":"A","account_type":"ZWYKŁY"},
            {"ticker":"EAH","market":"GPW","name":"Esotiq & Henderson","shares":500,"account_number":"B","account_type":"IKE"},
        ]
        result = build_dividend_forecast(self.conn, user_id=1, positions=positions, today="2026-09-06")
        self.assertEqual(result["market_event_count"], 2)
        self.assertEqual(result["owned_forecast_count"], 2)
        self.assertEqual(result["count"], 3)
        eah = [x for x in result["items"] if x["ticker"] == "EAH"]
        pzu = [x for x in result["items"] if x["ticker"] == "PZU"]
        self.assertEqual(len(eah), 2)
        self.assertTrue(all(x["owned"] for x in eah))
        self.assertEqual({x["expected_gross"] for x in eah}, {1500.0})
        self.assertEqual(len(pzu), 1)
        self.assertFalse(pzu[0]["owned"])
        self.assertIsNone(pzu[0]["expected_gross"])
        self.assertIsNone(pzu[0]["expected_tax"])
        self.assertIsNone(pzu[0]["expected_net"])
        self.assertEqual(result["expected_gross_pln"], 3000.0)


if __name__ == "__main__":
    unittest.main()
