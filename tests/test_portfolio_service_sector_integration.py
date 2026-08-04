import sqlite3
import unittest
from unittest.mock import patch

from app.core.services.portfolio_service import PortfolioService


class PortfolioServiceSectorIntegrationTests(unittest.TestCase):
    def setUp(self):
        raw_connection = sqlite3.connect(":memory:")
        raw_connection.row_factory = sqlite3.Row

        class NonClosingConnection:
            def __init__(self, connection):
                self.connection = connection

            def execute(self, *args, **kwargs):
                return self.connection.execute(*args, **kwargs)

            def executescript(self, *args, **kwargs):
                return self.connection.executescript(*args, **kwargs)

            def close(self):
                return None

        self.raw_connection = raw_connection
        self.connection = NonClosingConnection(raw_connection)
        self.connection.executescript(
            """
            CREATE TABLE trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_time TEXT NOT NULL,
                side TEXT NOT NULL,
                ticker TEXT NOT NULL,
                quantity REAL NOT NULL,
                price REAL NOT NULL,
                fee REAL NOT NULL DEFAULT 0,
                account_number TEXT NOT NULL,
                account_type TEXT NOT NULL
            );

            CREATE TABLE instruments (
                ticker TEXT PRIMARY KEY,
                ticker_full TEXT NOT NULL DEFAULT '',
                name TEXT NOT NULL DEFAULT '',
                market TEXT NOT NULL DEFAULT '',
                currency TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE quotes (
                ticker TEXT PRIMARY KEY,
                quote_time TEXT NOT NULL DEFAULT '',
                price REAL NOT NULL,
                currency TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE fx_rates (
                pair TEXT PRIMARY KEY,
                rate REAL NOT NULL
            );

            CREATE TABLE company_metadata (
                ticker TEXT PRIMARY KEY,
                sector TEXT NOT NULL DEFAULT '',
                liquidity_risk TEXT NOT NULL DEFAULT 'NORMALNE'
            );

            CREATE TABLE fundamentals (
                ticker TEXT NOT NULL,
                market TEXT NOT NULL DEFAULT '',
                sector TEXT NOT NULL DEFAULT '',
                UNIQUE(market, ticker)
            );

            INSERT INTO instruments(
                ticker,ticker_full,name,market,currency
            )
            VALUES(
                'PZU','PZU','PZU','GPW','PLN'
            );

            INSERT INTO trades(
                trade_time,side,ticker,quantity,price,fee,
                account_number,account_type
            )
            VALUES(
                '2026-08-04T10:00:00','BUY','PZU',10,60,0,
                'TEST','ZWYKŁY'
            );

            INSERT INTO quotes(
                ticker,quote_time,price,currency,source
            )
            VALUES(
                'PZU','2026-08-04T18:00:00',70,'PLN','TEST'
            );

            INSERT INTO fundamentals(ticker,market,sector)
            VALUES(
                'PZU','GPW','Financial Services'
            );
            """
        )

    def tearDown(self):
        self.raw_connection.close()

    def test_portfolio_service_exposes_fundamentals_sector(self):
        with patch(
            "app.core.services.portfolio_service.connect",
            return_value=self.connection,
        ):
            positions = PortfolioService().get_positions()

        self.assertEqual(len(positions), 1)
        self.assertEqual(
            positions[0].sector,
            "Financial Services",
        )


if __name__ == "__main__":
    unittest.main()
