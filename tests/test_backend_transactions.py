from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


REPORT = {
    "total": 2,
    "limit": 200,
    "offset": 0,
    "summary": {
        "buy_count": 1,
        "sell_count": 1,
        "quantity_total": 15.0,
        "turnover_total": 1650.0,
        "fees_total": 3.5,
    },
    "items": [
        {
            "id": 2,
            "xtb_id": "T2",
            "trade_time": "2026-02-01T10:00:00",
            "side": "SELL",
            "ticker": "ABC",
            "ticker_full": "ABC.PL",
            "name": "ABC SA",
            "market": "GPW",
            "currency": "PLN",
            "quantity": 5.0,
            "price": 130.0,
            "amount": 650.0,
            "fee": 1.5,
            "account_number": "ACC-1",
            "account_type": "ZWYKŁY",
            "source_file": "report.csv",
            "comment": "częściowa sprzedaż",
        },
        {
            "id": 1,
            "xtb_id": "T1",
            "trade_time": "2026-01-01T10:00:00",
            "side": "BUY",
            "ticker": "ABC",
            "ticker_full": "ABC.PL",
            "name": "ABC SA",
            "market": "GPW",
            "currency": "PLN",
            "quantity": 10.0,
            "price": 100.0,
            "amount": -1000.0,
            "fee": 2.0,
            "account_number": "ACC-1",
            "account_type": "ZWYKŁY",
            "source_file": "report.csv",
            "comment": "",
        },
    ],
}


class FakeAPI:
    calls = []
    closed = 0

    def transaction_list(self, *, user_id=None, **filters):
        type(self).calls.append(filters)
        return REPORT

    def close(self):
        type(self).closed += 1


class BackendTransactionsTests(unittest.TestCase):
    def setUp(self):
        FakeAPI.calls = []
        FakeAPI.closed = 0
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_returns_typed_transaction_history(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/transactions")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["total"], 2)
        self.assertEqual(data["summary"]["buy_count"], 1)
        self.assertEqual(data["items"][0]["side"], "SELL")
        self.assertEqual(data["items"][0]["market"], "GPW")
        self.assertEqual(FakeAPI.closed, 1)

    def test_passes_filters_and_pagination(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/transactions",
                params={
                    "account_number": "ACC-1",
                    "ticker": "abc",
                    "side": "BUY",
                    "date_from": "2026-01-01",
                    "date_to": "2026-12-31",
                    "limit": 25,
                    "offset": 50,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            FakeAPI.calls[-1],
            {
                "account_number": "ACC-1",
                "ticker": "abc",
                "side": "BUY",
                "date_from": "2026-01-01",
                "date_to": "2026-12-31",
                "limit": 25,
                "offset": 50,
            },
        )

    def test_rejects_invalid_pagination(self):
        with TestClient(self.app) as client:
            too_large = client.get("/api/v1/transactions", params={"limit": 501})
            negative = client.get("/api/v1/transactions", params={"offset": -1})

        self.assertEqual(too_large.status_code, 422)
        self.assertEqual(negative.status_code, 422)

    def test_operation_id_is_stable(self):
        operation = self.app.openapi()["paths"]["/api/v1/transactions"]["get"]
        self.assertEqual(operation["operationId"], "transactions.list")
