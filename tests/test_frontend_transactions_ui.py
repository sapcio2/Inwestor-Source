from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    def close(self):
        pass


class FrontendTransactionsUiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_transactions_module_is_available(self):
        with TestClient(self.app) as client:
            response = client.get("/static/transactions.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn("class TransactionsView", response.text)
        self.assertIn("[data-transactions-sort]", response.text)
        self.assertIn("transactions-date-from", response.text)
        self.assertIn(
            "transaction-side-${side.toLowerCase()}",
            response.text,
        )

    def test_api_exports_transactions_request(self):
        with TestClient(self.app) as client:
            response = client.get("/static/api.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn("function getTransactions()", response.text)
        self.assertIn(
            'requestJson("/api/v1/transactions?limit=500")',
            response.text,
        )
        self.assertIn("getTransactions,", response.text)

    def test_app_loads_and_renders_transactions(self):
        with TestClient(self.app) as client:
            response = client.get("/static/app.js")

        self.assertEqual(response.status_code, 200)
        self.assertIn('from "./transactions.js"', response.text)
        self.assertIn(
            "const transactionsView = new TransactionsView(document)",
            response.text,
        )
        self.assertIn(
            '["transactionsData", getTransactions()]',
            response.text,
        )
        self.assertIn(
            "transactionsView.setData(state.transactionsData)",
            response.text,
        )

    def test_index_contains_transactions_view(self):
        with TestClient(self.app) as client:
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        for marker in (
            'data-view-target="transactions-view"',
            'id="transactions-view"',
            'id="transactions-search"',
            'id="transactions-account-filter"',
            'id="transactions-side-filter"',
            'id="transactions-date-from"',
            'id="transactions-date-to"',
            'id="transactions-items-body"',
            'data-transactions-sort="trade_time"',
            'id="transactions-turnover-total"',
        ):
            self.assertIn(marker, response.text)

    def test_styles_include_transactions_layout(self):
        with TestClient(self.app) as client:
            response = client.get("/static/styles.css")

        self.assertEqual(response.status_code, 200)
        self.assertIn(".transactions-summary-grid", response.text)
        self.assertIn(".transactions-toolbar", response.text)
        self.assertIn(".transactions-table", response.text)
        self.assertIn(".transaction-side-buy", response.text)
        self.assertIn(".transaction-side-sell", response.text)
