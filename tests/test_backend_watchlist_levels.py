from __future__ import annotations
import sqlite3
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.database.db import init_schema

class BackendWatchlistLevelsTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:", check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        init_schema(self.connection)
        self.connection.execute("INSERT INTO watchlist(ticker,name,market,currency,buy1,buy2,buy3,enabled) VALUES('AAA','Alpha','GPW','PLN',10,9,8,1)")
        self.connection.commit()
        from app.api.internal import InwestorAPI
        self.app = create_app(settings=BackendSettings(auth_required=False), api_factory=lambda: InwestorAPI(self.connection))
        self.client = TestClient(self.app)

    def tearDown(self): self.connection.close()

    def test_patch_updates_levels(self):
        response = self.client.patch("/api/v1/watchlist/GPW/AAA/levels", json={"buy1": 12, "buy2": 11, "buy3": 10, "stop_loss": 9, "take_profit": 16, "notes": "plan"})
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["buy2"], 11)
        self.assertEqual(body["take_profit"], 16)
        self.assertEqual(body["notes"], "plan")

    def test_invalid_order_is_rejected(self):
        response = self.client.patch("/api/v1/watchlist/GPW/AAA/levels", json={"buy1": 8, "buy2": 9, "buy3": 7})
        self.assertEqual(response.status_code, 422)

    def test_openapi_is_documented(self):
        operation = self.client.get("/openapi.json").json()["paths"]["/api/v1/watchlist/{market}/{ticker}/levels"]["patch"]
        self.assertEqual(operation["operationId"], "watchlist.update_levels")
        self.assertTrue(operation["description"])

if __name__ == "__main__": unittest.main()
