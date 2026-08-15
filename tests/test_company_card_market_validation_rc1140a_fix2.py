from __future__ import annotations

import sqlite3
import unittest
from unittest.mock import patch
import pandas as pd

from app.backend.company_card import company_card_history


class CompanyCardMarketValidationRC1140aFix2Tests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            "CREATE TABLE instruments(ticker TEXT, market TEXT, name TEXT, ticker_full TEXT, currency TEXT)"
        )
        self.conn.executemany(
            "INSERT INTO instruments VALUES(?,?,?,?,?)",
            [
                ("AMZN", "USA", "Amazon", "AMZN.US", "USD"),
                ("PZU", "GPW", "PZU", "PZU.PL", "PLN"),
            ],
        )

    def tearDown(self):
        self.conn.close()

    def frame(self):
        idx = pd.date_range("2025-01-01", periods=260, freq="D")
        base = pd.Series(range(260), index=idx, dtype=float) + 100.0
        return pd.DataFrame(
            {"Open": base - 1, "High": base + 2, "Low": base - 2, "Close": base, "Volume": 1000},
            index=idx,
        )

    def test_wrong_market_reports_available_market(self):
        with self.assertRaisesRegex(
            ValueError,
            r"^AMZN nie znaleziono na GPW\. Instrument jest dostępny na rynku USA\.$",
        ):
            company_card_history(self.conn, market="GPW", ticker="AMZN", period="1m")

    def test_wrong_market_works_both_directions(self):
        with self.assertRaisesRegex(
            ValueError,
            r"^PZU nie znaleziono na USA\. Instrument jest dostępny na rynku GPW\.$",
        ):
            company_card_history(self.conn, market="USA", ticker="PZU", period="1m")

    def test_unknown_ticker_reports_not_found(self):
        with self.assertRaisesRegex(ValueError, r"^Nie znaleziono instrumentu XYZABC\.$"):
            company_card_history(self.conn, market="USA", ticker="XYZABC", period="1m")

    @patch("app.backend.company_card.history")
    def test_valid_pair_still_returns_native_currency(self, mocked):
        mocked.return_value = self.frame()
        data = company_card_history(self.conn, market="USA", ticker="AMZN", period="6m")
        self.assertEqual(data["market"], "USA")
        self.assertEqual(data["currency"], "USD")


if __name__ == "__main__":
    unittest.main()
