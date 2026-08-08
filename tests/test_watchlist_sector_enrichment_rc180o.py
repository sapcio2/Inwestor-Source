import sqlite3
import unittest
from app.backend.routes import watchlist as route

class API:
    def __init__(self, connection):
        self.connection = connection

class Tests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("CREATE TABLE fundamentals (market TEXT,ticker TEXT,sector TEXT,updated_at TEXT)")
        self.conn.executemany(
            "INSERT INTO fundamentals VALUES(?,?,?,?)",
            [
                ("GPW","ENA","Utilities","2026-08-08T10:00:00"),
                ("GPW","ENA","Old Utilities","2026-08-07T10:00:00"),
                ("GPW","BDX","Industrials","2026-08-08T10:00:00"),
            ],
        )
    def tearDown(self):
        self.conn.close()
    def test_latest_sector(self):
        data = route._fundamentals_sector_map(API(self.conn))
        self.assertEqual(data[("GPW","ENA")], "Utilities")
    def test_fallback(self):
        data = route._fundamentals_sector_map(API(self.conn))
        self.assertEqual(route._sector_fallback({"market":"gpw","ticker":"ena","sector":""},data),"Utilities")
    def test_existing_sector_wins(self):
        data = route._fundamentals_sector_map(API(self.conn))
        self.assertEqual(route._sector_fallback({"market":"GPW","ticker":"ENA","sector":"Energetyka"},data),"Energetyka")
