from datetime import date, timedelta
import sqlite3
import unittest

from app.services.historical_prices import save_daily_history
from app.services.historical_scenario_engine import analyze_historical_scenario


class HistoricalScenarioEngineRC1170dTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("""CREATE TABLE market_intelligence_universe(
            market TEXT,ticker TEXT,name TEXT,currency TEXT,provider_ticker TEXT)""")
        self.conn.execute(
            "INSERT INTO market_intelligence_universe VALUES(?,?,?,?,?)",
            ("USA", "NVDA", "Nvidia", "USD", "NVDA"),
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def _save_series(self, days=900, start=100.0, daily_step=0.05):
        first = date(2022, 1, 1)
        rows = [
            {"price_date": (first + timedelta(days=i)).isoformat(),
             "close_price": start + daily_step * i}
            for i in range(days)
        ]
        save_daily_history(
            self.conn, market="USA", ticker="NVDA",
            provider_ticker="NVDA", currency="USD", rows=rows,
        )

    def test_12_month_analysis_returns_distribution_and_drawdown(self):
        self._save_series()
        result = analyze_historical_scenario(
            self.conn, ticker="NVDA", market="USA",
            horizon_months=12, quantity=10,
        )
        self.assertEqual(result["status"], "OK")
        self.assertGreater(result["window_count"], 30)
        self.assertEqual(result["currency"], "USD")
        for key in ("median_pct","p10_pct","p25_pct","p75_pct","p90_pct",
                    "positive_windows_pct","best_pct","worst_pct"):
            self.assertIn(key, result["return_stats"])
        self.assertIn("worst_max_drawdown_pct", result["drawdown_stats"])
        self.assertEqual(result["reference"]["quantity"], 10)

    def test_falling_history_reports_negative_drawdown_and_returns(self):
        self._save_series(start=200.0, daily_step=-0.1)
        result = analyze_historical_scenario(
            self.conn, ticker="NVDA", market="USA", horizon_months=12,
        )
        self.assertLess(result["return_stats"]["median_pct"], 0)
        self.assertLess(result["drawdown_stats"]["worst_max_drawdown_pct"], 0)

    def test_short_history_returns_insufficient_status_without_guessing(self):
        self._save_series(days=150)
        result = analyze_historical_scenario(
            self.conn, ticker="NVDA", market="USA", horizon_months=12,
        )
        self.assertEqual(result["status"], "INSUFFICIENT_HISTORY")
        self.assertEqual(result["window_count"], 0)
        self.assertEqual(result["return_stats"], {})

    def test_invalid_horizon_is_rejected(self):
        self._save_series()
        with self.assertRaises(ValueError):
            analyze_historical_scenario(
                self.conn, ticker="NVDA", market="USA", horizon_months=18,
            )

    def test_engine_does_not_fetch_network_data(self):
        source = open("app/services/historical_scenario_engine.py", encoding="utf-8").read()
        self.assertNotIn("yfinance", source)
        self.assertNotIn("_fetch_yahoo_daily", source)
        self.assertIn("read_instrument_history", source)


if __name__ == "__main__":
    unittest.main()
