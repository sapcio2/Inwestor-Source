import sqlite3
import unittest

from app.portfolio.positions import valued_positions


def create_connection():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row

    connection.executescript(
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
        """
    )

    connection.execute(
        """
        INSERT INTO fx_rates(pair, rate)
        VALUES('USDPLN', 4.0)
        """
    )

    return connection


def add_position(
    connection,
    *,
    ticker,
    market,
    currency,
    price=100.0,
):
    connection.execute(
        """
        INSERT INTO instruments(
            ticker,ticker_full,name,market,currency
        )
        VALUES(?,?,?,?,?)
        """,
        (
            ticker,
            ticker,
            ticker,
            market,
            currency,
        ),
    )
    connection.execute(
        """
        INSERT INTO trades(
            trade_time,side,ticker,quantity,price,fee,
            account_number,account_type
        )
        VALUES(
            '2026-08-04T10:00:00','BUY',?,?,?,0,
            'TEST','ZWYKŁY'
        )
        """,
        (
            ticker,
            10,
            price,
        ),
    )
    connection.execute(
        """
        INSERT INTO quotes(
            ticker,quote_time,price,currency,source
        )
        VALUES(?,?,?,?,?)
        """,
        (
            ticker,
            "2026-08-04T18:00:00",
            price,
            currency,
            "TEST",
        ),
    )


class PortfolioPositionSectorSourceTests(unittest.TestCase):
    def setUp(self):
        self.connection = create_connection()

    def tearDown(self):
        self.connection.close()

    def test_fundamentals_sector_has_priority(self):
        add_position(
            self.connection,
            ticker="AAPL",
            market="USA",
            currency="USD",
        )
        self.connection.execute(
            """
            INSERT INTO fundamentals(ticker,market,sector)
            VALUES('AAPL','USA','Technology')
            """
        )
        self.connection.execute(
            """
            INSERT INTO company_metadata(
                ticker,sector,liquidity_risk
            )
            VALUES('AAPL','Legacy Sector','NISKIE')
            """
        )

        result = valued_positions(self.connection)

        self.assertEqual(result[0]["sector"], "Technology")
        self.assertEqual(result[0]["liquidity_risk"], "NISKIE")

    def test_company_metadata_is_fallback(self):
        add_position(
            self.connection,
            ticker="PKO",
            market="GPW",
            currency="PLN",
        )
        self.connection.execute(
            """
            INSERT INTO company_metadata(
                ticker,sector,liquidity_risk
            )
            VALUES('PKO','Financial Services','NORMALNE')
            """
        )

        result = valued_positions(self.connection)

        self.assertEqual(
            result[0]["sector"],
            "Financial Services",
        )

    def test_missing_sector_remains_unassigned(self):
        add_position(
            self.connection,
            ticker="EDL",
            market="GPW",
            currency="PLN",
        )

        result = valued_positions(self.connection)

        self.assertEqual(
            result[0]["sector"],
            "Nieprzypisany",
        )

    def test_fundamentals_are_matched_by_market_and_ticker(self):
        add_position(
            self.connection,
            ticker="ABC",
            market="GPW",
            currency="PLN",
        )
        self.connection.execute(
            """
            INSERT INTO fundamentals(ticker,market,sector)
            VALUES('ABC','USA','Technology')
            """
        )
        self.connection.execute(
            """
            INSERT INTO fundamentals(ticker,market,sector)
            VALUES('ABC','GPW','Industrials')
            """
        )

        result = valued_positions(self.connection)

        self.assertEqual(result[0]["sector"], "Industrials")


if __name__ == "__main__":
    unittest.main()
