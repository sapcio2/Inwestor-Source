import sqlite3
import unittest
from app.backend.comparable_valuation import comparable_valuation

class T(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        CREATE TABLE fundamentals (
            ticker TEXT, market TEXT, updated_at TEXT,
            sector TEXT, industry TEXT,
            pe REAL, pb REAL, ev_ebitda REAL, market_cap REAL
        );
        CREATE TABLE quotes (ticker TEXT, price REAL);
        """)
        rows = [
            ("AAA","GPW","2026-01-01","Technology","IT Services",10,2,7,1000),
            ("AAB","GPW","2026-01-01","Technology","IT Services",11,2.1,7.5,1000),
            ("AAC","GPW","2026-01-01","Technology","IT Services",12,2.2,8,1000),
            ("AAD","GPW","2026-01-01","Technology","IT Services",13,2.3,8.5,1000),
            ("ZZZ","GPW","2026-01-01","Technology","Software",30,8,20,1000),
        ]
        self.db.executemany(
            "INSERT INTO fundamentals VALUES (?,?,?,?,?,?,?,?,?)",
            rows,
        )
        self.db.execute("INSERT INTO quotes VALUES (?,?)", ("AAA", 100.0))

    def tearDown(self):
        self.db.close()

    def test_industry_peers_have_priority(self):
        result = comparable_valuation(self.db, market="GPW", ticker="AAA")
        self.assertTrue(result["models"])
        self.assertTrue(
            all(item["peer_source"] == "INDUSTRY" for item in result["models"])
        )
